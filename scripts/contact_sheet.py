# -*- coding: utf-8 -*-
"""Contact sheet for whole-deck QC (review the sheet, never the 4K originals).

Accepts deck.json (uses its outdir + slide order) or a directory of PNGs (name order).

Usage:
  python contact_sheet.py deck.json [--out _contact.jpg] [--cols 4] [--width 460]
  python contact_sheet.py path/to/png_dir --out sheet.jpg
"""
import argparse
import json
import os
import sys

from PIL import Image, ImageDraw

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def load_order(target):
    if os.path.isdir(target):
        ids = [os.path.splitext(f)[0] for f in sorted(os.listdir(target))
               if f.lower().endswith(".png")]
        return target, ids
    cfg = json.load(open(target, encoding="utf-8"))
    base_dir = os.path.dirname(os.path.abspath(target))
    outdir = os.path.join(base_dir, cfg.get("outdir", "png"))
    return outdir, [s["id"] for s in cfg["slides"]]


def main():
    parser = argparse.ArgumentParser(description="build a contact sheet for deck QC")
    parser.add_argument("target", help="deck.json or a directory of PNGs")
    parser.add_argument("--out", help="output JPEG (default: _contact.jpg next to target)")
    parser.add_argument("--cols", type=int, default=4)
    parser.add_argument("--width", type=int, default=460, help="thumbnail width px")
    args = parser.parse_args()

    png_dir, ids = load_order(args.target)
    if not ids:
        sys.exit("nothing to sheet in " + args.target)

    thumb_w, pad, label_h = args.width, 12, 30
    thumb_h = int(thumb_w * 9 / 16)
    rows = (len(ids) + args.cols - 1) // args.cols
    sheet_w = args.cols * thumb_w + (args.cols + 1) * pad
    sheet_h = rows * (thumb_h + label_h + pad) + pad
    sheet = Image.new("RGB", (sheet_w, sheet_h), (12, 13, 16))
    draw = ImageDraw.Draw(sheet)

    missing = []
    for i, sid in enumerate(ids):
        row, col = divmod(i, args.cols)
        x = pad + col * (thumb_w + pad)
        y = pad + row * (thumb_h + label_h + pad)
        png = os.path.join(png_dir, sid + ".png")
        if os.path.exists(png):
            thumb = Image.open(png).convert("RGB").resize((thumb_w, thumb_h), Image.LANCZOS)
            sheet.paste(thumb, (x, y))
        else:
            draw.rectangle([x, y, x + thumb_w, y + thumb_h], outline=(120, 70, 50))
            missing.append(sid)
        draw.text((x + 4, y + thumb_h + 6), sid, fill=(200, 170, 120))

    default_dir = args.target if os.path.isdir(args.target) else os.path.dirname(os.path.abspath(args.target))
    out = args.out or os.path.join(default_dir, "_contact.jpg")
    sheet.save(out, quality=82)
    note = " (" + ", ".join(missing) + ")" if missing else ""
    print("contact -> %s  %dx%d  pages %d  missing %d%s"
          % (out, sheet_w, sheet_h, len(ids), len(missing), note))


if __name__ == "__main__":
    main()
