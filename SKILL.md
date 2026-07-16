---
name: deck-studio
description: 从零到成品的 PPT 生产全流程——先访谈补全信息(听众/目的/场景/风格),生成白底黑字的可编辑网页大纲母版作为「文字唯一权威源」,文字定稿后自动派生 deck.json 并用 gpt-image-2 逐页生成 4K 整图,装配成纯图 PPTX + 自包含内联 HTML。适用于任意 PPT。Use when 用户要"做 PPT/演示文稿/幻灯片""给你资料帮我做一套 PPT""先出大纲再出全图 PPT""从需求开始做课程/分享/提案/路演 deck",尤其需要在网页上反复改文字定稿、再出精美纯图。NOT for 单张海报(用 poster-toolkit)、单图/配图(用 codex-image);已有定稿大纲、只差把文字变成图且无需访谈与网页大纲环节时,可直接用 fullimage-deck。
---

# Deck Studio — 从访谈到纯图 PPT 的全流程

一条产线四阶段：**访谈补全 → 网页大纲定稿 → 派生 → 生图装配**。中间态是一份设计过的网页大纲查看器（白底黑字·卡片墙 + 灯箱 + 讲稿层），逐页用内建版式 class 手排；它是**文字的唯一权威源**：网页版文字活在手排的富 HTML 里，纯图版 prompt 的文字来自同一 section 的 `data-title`/`data-sum`。`deck.json` 由它派生、永不手改。每页最终 = 一张 gpt-image-2 直接生成的 4K 整图（中文排版画进画面），按序贴进 16:9 PPTX。

## 硬性纪律（先读，每条都是返工换来的）

1. **文字唯一权威源**：文字只活在大纲 HTML 的 `<section class="page">` 里——网页版文字在手排的富 HTML 中，纯图版 prompt 的文字来自同一 section 的 `data-title`/`data-sum`（同处手写、不分家）。`deck.json` 是 `outline_to_deck.py` 的派生产物，**永不手改**（个别页 prompt 微调是例外，见 outline-schema §6）。改文字 = 改大纲 → 重派生 → 只重生变动页。这消灭了"内容存两份、改一处漏一处"的坑。
2. **定稿闸门**：文字没在网页大纲里 100% 冻结（用户逐页确认），**绝不进生图**。4K 一张 120–140s + 计费，返工代价高——闸门是省钱省时的关键。
3. **样张门**：批量前必须 `--only` 先出 1–2 张代表页（1 张信息密内容页 + 1 张分隔/人物页）给用户确认。"高级感/简洁/纯图"这类词有歧义，样张是唯一消歧手段；新风格（非黑金默认）不可跳。
4. **改动永远单页增量**：错字/换图用 `--only <id> --force`，永不整片重跑。
5. **真人页必须有本人照片**（走锁脸）；没照片不画真人。
6. **页数只多不少**：密集页拆 a/b 是加分，"页面变少"是真实差评。

规则出处与 API 限制、审图纪律、体积瘦身见 [references/pitfalls.md](references/pitfalls.md)。

## Step 0 环境（一次性）

工作目录建在**用户项目下**（如 `<项目>/deck/`），不放 session scratchpad（跨 session 会丢）。依赖用 uv（本机 PEP 668）：

```bash
cd <workdir> && uv venv .venv && VIRTUAL_ENV=.venv uv pip install requests pillow python-pptx beautifulsoup4
```

生图需要 OpenAI 凭据（env `OPENAI_API_KEY`/`OPENAI_BASE_URL`，否则脚本自动从 `~/.claude/settings.local.json` 发现）和代理（env `HTTPS_PROXY`，默认 `127.0.0.1:10808`）。

## 阶段① 访谈补全 → 页面规划

按 [references/interview.md](references/interview.md) 聊天式收齐：目的·期望行动 / 听众 / 场景 / 时长页数 / 主线结构 / 素材 / 风格基调 / 硬约束。**一次问 2–3 个，有素材先读再问**。产出一张页面规划表（每页 id/版式/一句话内容），用户确认后进②。

## 阶段② 网页大纲母版 → 文字定稿（闸门）

拷 `assets/outline-template.html` 到工作目录当大纲（一套白底黑字 viewer：卡片墙 + 灯箱 + 讲稿层，chrome 内建勿动），按规划表逐页手排：
- 顶部 `#deck-config` 填 title/size/风格槽位（`style` 只驱动纯图版，见 [prompt-cookbook.md](references/prompt-cookbook.md) §7）。
- 每页一个 `<section class="page" data-id data-ch data-title data-sum …>`：用模板**内建版式 class** 手排设计页（`.kick`/`.stats`/`.pts`/`.two`/`.ladder`/… 见 [outline-schema.md](references/outline-schema.md) §5），可选 `<div class="pnotes">` 写讲稿。同步把该页要进纯图版的文字凝进 `data-title`/`data-sum`。属性、版式 class、版式键、派生映射全见 [outline-schema.md](references/outline-schema.md)。

把大纲给用户在浏览器打开（网页版=白底黑字工作稿，卡片墙点开进灯箱逐页看），**逐页改文字/版式到满意**。这一步不碰生图。文字冻结 = 过闸门。

## 阶段③ 派生 deck.json

```bash
python <skill>/scripts/outline_to_deck.py outline.html          # → deck.json（覆盖，安全）
python <skill>/scripts/gen_deck.py deck.json --dry-run           # 打印每页 prompt，肉眼过一遍
```

deck.json 每页 prompt = STYLE 块（据 deck-config.style 自动拼）+ 版式公式（填入该页文字）。

## 阶段④ 样张门 → 批量生图 → QC → 装配交付

```bash
python <skill>/scripts/gen_deck.py deck.json --only S03,K01      # 样张，给用户确认
python <skill>/scripts/gen_deck.py deck.json                     # 确认后全量；缓存续跑，中断重跑只补缺
python <skill>/scripts/contact_sheet.py deck.json                # → _contact.jpg，读这张审全片
python <skill>/scripts/gen_deck.py deck.json --only S07 --force  # 错页单页重出
```

逐页五查：字正确 / 数字正确 / 版式符合规划 / 风格统一 / 字号不过大（数据页数字高发，重点核）。**4K 原图别读进上下文**（单张 8–11MB），审图读 contact sheet。

交付：

```bash
python <skill>/scripts/assemble_pptx.py deck.json --out "<交付路径>.pptx"   # 纯图 PPTX
python <skill>/scripts/inline_html.py deck.json outline.html               # 自包含内联 HTML（离线可发）
```

向用户报告：页数、体积、交付路径、各页版式；把 contact sheet 一并给用户复核。

## 改字→重出图（交付后迭代）

改大纲那页文字 → `outline_to_deck.py` 重派生 → `gen_deck.py --only <id> --force` 只重生该页 → 需要自包含 HTML 再跑 `inline_html.py`。

## 参考文件

- [references/interview.md](references/interview.md) — 阶段①访谈清单 + 主线结构模板
- [references/outline-schema.md](references/outline-schema.md) — 大纲 `<section class="page" data-*>` 结构 + 内建版式 class + 版式键表 + 派生映射
- [references/prompt-cookbook.md](references/prompt-cookbook.md) — STYLE 块 / 版式公式 / 锁脸模板 / 换风格 / 文字规则
- [references/pitfalls.md](references/pitfalls.md) — 规则出处、API 约束、唯一权威源纪律、体积与红线
- `assets/outline-template.html` — 大纲母版（拷走填内容）
