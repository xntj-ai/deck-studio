# -*- coding: utf-8 -*-
"""Batch-generate full-bleed deck slides with gpt-image-2 (text-to-image + likeness edits).

Single source of truth = deck.json (slide order there = final deck order):
{
  "outdir": "png",                  # relative to deck.json (absolute also works)
  "size": "3840x2160",              # each dimension must be divisible by 16
  "quality": "high",
  "workers": 6,
  "min_bytes": 400000,              # optional cache threshold; auto-derived if omitted
  "slides": [
    {"id": "S01", "prompt": "..."},
    {"id": "K01", "prompt": "...", "photo": "assets/person.jpg"}
  ]
}

photo present -> POST /images/edits (preserves that person's likeness)
photo absent  -> POST /images/generations

Usage:
  python gen_deck.py deck.json                 # all missing pages (cached skipped)
  python gen_deck.py deck.json --only S01,K01  # sample gate / selective pages
  python gen_deck.py deck.json --force         # ignore cache for selected pages
  python gen_deck.py deck.json --dry-run       # validate + print prompts, no API calls

Credentials: env OPENAI_API_KEY / OPENAI_BASE_URL, else ~/.claude/settings.local.json.
Proxy: env HTTPS_PROXY, else http://127.0.0.1:10808. Exits 1 if any page failed.
"""
import argparse
import base64
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import requests

SETTINGS = os.path.expanduser("~/.claude/settings.local.json")


def find_key(obj, target):
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key == target and isinstance(value, str):
                return value
            found = find_key(value, target)
            if found:
                return found
    elif isinstance(obj, list):
        for item in obj:
            found = find_key(item, target)
            if found:
                return found
    return None


def load_config(deck_path):
    cfg = json.load(open(deck_path, encoding="utf-8"))
    slides = cfg.get("slides") or []
    if not slides:
        sys.exit("deck.json has no slides")
    ids = [s["id"] for s in slides]
    duplicate_ids = {i for i in ids if ids.count(i) > 1}
    if duplicate_ids:
        sys.exit("duplicate slide ids: %s" % ", ".join(sorted(duplicate_ids)))
    size = cfg.get("size", "3840x2160")
    width, height = (int(x) for x in size.lower().split("x"))
    if width % 16 or height % 16:
        sys.exit("size %s rejected: each dimension must be divisible by 16 "
                 "(3840x2160 / 2048x1152 OK — 1920x1080 is NOT). The API also enforces "
                 "a minimum pixel budget: sizes around 1024x576 get HTTP 400" % size)
    base_dir = os.path.dirname(os.path.abspath(deck_path))
    outdir = os.path.join(base_dir, cfg.get("outdir", "png"))
    min_bytes = cfg.get("min_bytes") or (400000 if min(width, height) >= 2000 else 60000)
    return cfg, slides, size, outdir, base_dir, min_bytes


def resolve_credentials():
    key = os.environ.get("OPENAI_API_KEY")
    base = os.environ.get("OPENAI_BASE_URL")
    if not key or not base:
        try:
            settings = json.load(open(SETTINGS, encoding="utf-8"))
        except OSError:
            settings = {}
        key = key or find_key(settings, "OPENAI_API_KEY")
        base = base or find_key(settings, "OPENAI_BASE_URL") or "https://api.openai.com/v1"
    if not key:
        sys.exit("no OPENAI_API_KEY in env or " + SETTINGS)
    return key, base.rstrip("/")


def generate_one(slide, ctx):
    sid = slide["id"]
    out_path = os.path.join(ctx["outdir"], sid + ".png")
    if not ctx["force"] and os.path.exists(out_path) and os.path.getsize(out_path) > ctx["min_bytes"]:
        return sid, "cached"
    photo = slide.get("photo")
    last_error = ""
    for attempt in range(4):
        try:
            if photo:
                photo_path = os.path.join(ctx["base_dir"], photo)
                mime = "image/png" if photo_path.lower().endswith(".png") else "image/jpeg"
                with open(photo_path, "rb") as f:
                    response = requests.post(
                        ctx["base"] + "/images/edits", headers=ctx["headers"],
                        files={"image": (os.path.basename(photo_path), f, mime)},
                        data={"model": "gpt-image-2", "prompt": slide["prompt"],
                              "size": ctx["size"], "quality": ctx["quality"]},
                        proxies=ctx["proxies"], timeout=600)
            else:
                response = requests.post(
                    ctx["base"] + "/images/generations", headers=ctx["headers"],
                    json={"model": "gpt-image-2", "prompt": slide["prompt"],
                          "size": ctx["size"], "quality": ctx["quality"], "n": 1},
                    proxies=ctx["proxies"], timeout=600)
            if response.status_code == 200:
                first = response.json()["data"][0]
                if first.get("b64_json"):
                    raw = base64.b64decode(first["b64_json"])
                else:
                    raw = requests.get(first["url"], proxies=ctx["proxies"], timeout=600).content
                with open(out_path, "wb") as f:
                    f.write(raw)
                return sid, "OK %.1fMB" % (len(raw) / 1e6)
            if response.status_code == 429 or response.status_code >= 500:
                last_error = "HTTP %d" % response.status_code
                time.sleep(15 * (attempt + 1))
                continue
            return sid, "FAIL HTTP %d %s" % (response.status_code, response.text[:160])
        except Exception as e:
            last_error = repr(e)[:140]
            time.sleep(10 * (attempt + 1))
    return sid, "FAIL " + last_error


def main():
    parser = argparse.ArgumentParser(description="generate deck slides via gpt-image-2")
    parser.add_argument("deck", help="path to deck.json")
    parser.add_argument("--only", help="comma-separated slide ids (sample gate / regen)")
    parser.add_argument("--force", action="store_true", help="regenerate even if cached")
    parser.add_argument("--dry-run", action="store_true", help="print resolved prompts, no API calls")
    parser.add_argument("--workers", type=int, help="override workers from deck.json")
    args = parser.parse_args()

    cfg, slides, size, outdir, base_dir, min_bytes = load_config(args.deck)
    if args.only:
        wanted = {s.strip() for s in args.only.split(",") if s.strip()}
        unknown = wanted - {s["id"] for s in slides}
        if unknown:
            sys.exit("unknown ids: %s" % ", ".join(sorted(unknown)))
        slides = [s for s in slides if s["id"] in wanted]

    for slide in slides:
        if slide.get("photo") and not os.path.exists(os.path.join(base_dir, slide["photo"])):
            sys.exit("photo not found for %s: %s" % (slide["id"], slide["photo"]))

    if args.dry_run:
        print("deck: %d slides selected | size %s | outdir %s | min_bytes %d"
              % (len(slides), size, outdir, min_bytes))
        for slide in slides:
            kind = "EDIT(photo=%s)" % slide["photo"] if slide.get("photo") else "GEN"
            print("\n[%s] %s\n%s" % (slide["id"], kind, slide["prompt"]))
        return

    key, base = resolve_credentials()
    proxy = os.environ.get("HTTPS_PROXY") or "http://127.0.0.1:10808"
    os.makedirs(outdir, exist_ok=True)
    ctx = {"outdir": outdir, "base_dir": base_dir, "size": size,
           "quality": cfg.get("quality", "high"), "min_bytes": min_bytes, "force": args.force,
           "base": base, "headers": {"Authorization": "Bearer " + key},
           "proxies": {"http": proxy, "https": proxy}}
    workers = args.workers or cfg.get("workers", 6)
    print("generating %d pages | size %s | workers %d -> %s"
          % (len(slides), size, workers, outdir), flush=True)
    failed, done = [], 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(generate_one, slide, ctx): slide["id"] for slide in slides}
        for future in as_completed(futures):
            sid, status = future.result()
            done += 1
            print("[%2d/%2d] %-14s %s" % (done, len(slides), sid, status), flush=True)
            if status.startswith("FAIL"):
                failed.append(sid)
    if failed:
        print("FAILED: " + ", ".join(sorted(failed)), flush=True)
        sys.exit(1)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
