# Deck Studio — 从访谈到纯图 PPT 的全流程

> Claude Code skill：给点资料、聊两句，先出一版**可反复改的白底黑字网页大纲**；文字定稿后，自动生成整套**统一风格的纯图 PPT**。过去五到七天的活，现在十几分钟。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-blueviolet.svg)](https://claude.com/claude-code)

---

## 是什么

现在的 AI PPT 工具几乎都在卷一件没用的事：如何生成一个"可以拖动、可以单字编辑"的 PPTX。可 PPT 的全称是 **PowerPoint** —— 它要的是 *power the point*：在演讲时用视觉强调你的观点、影响你的听众。仅此而已。没人真的需要一个能用鼠标拖来拖去的文件。

**Deck Studio** 把"用 AI 做一套 PPT"重新拆成一条产线：先聊清楚要讲给谁、想让对方做什么，出一版便宜易改的网页大纲；文字定稿后，用 [GPT Image 2](https://platform.openai.com/) 并发把每一页画成一张 4K 整图，装配成 16:9 的纯图 PPTX。适用于任意 PPT —— 课程、分享、提案、路演。

---

## 为什么和别的不一样

一句话：**文字只有一处权威源。**

| | 常见做法 | Deck Studio |
|---|---|---|
| 文字存哪 | 大纲一份、生成脚本里又抄一份，改一处漏一处 | **只存网页大纲 HTML**，生成配置由脚本派生、永不手改 |
| 什么时候出图 | 边写边生，反复烧钱返工 | **定稿闸门**：文字在网页里 100% 冻结前，绝不进生图 |
| 改一句话 | 重跑整片 | 重派生 → 只重生变动的那一页 |

网页大纲是白底黑字的"工作稿"，专门用来快速审文字和结构；最终的审美在纯图版里。两者同一份 HTML，一键切换。

---

## 四阶段流程

| 阶段 | 做什么 | 产物 |
|---|---|---|
| ① 访谈补全 | Claude 反问你：听众 / 目的·期望行动 / 场景 / 时长页数 / 主线 / 风格 / 素材 | 页面规划表 |
| ② 网页大纲定稿 | 套模板逐页填文字，浏览器里反复改到满意（**闸门**） | `outline.html`（文字唯一权威源） |
| ③ 派生 | `outline_to_deck.py` 把每页 `<section>` 自动变成生图配置 | `deck.json` |
| ④ 生图装配 | 样张门 → 并发出图 → QC → 装配 | 纯图 PPTX + 自包含内联 HTML |

---

## 安装

```bash
git clone https://github.com/xntj-ai/deck-studio.git ~/.claude/skills/deck-studio
```

Claude Code 启动时自动加载；也可以直接说"帮我做个 XX 的 PPT / 先出大纲"触发。

### 运行依赖

生图/装配脚本需要 Python 环境（建议 uv）：

```bash
cd <你的工作目录> && uv venv .venv \
  && VIRTUAL_ENV=.venv uv pip install requests pillow python-pptx beautifulsoup4
```

### 凭据（生图阶段才需要）

- `OPENAI_API_KEY` / `OPENAI_BASE_URL`：环境变量优先，否则脚本自动从 `~/.claude/settings.local.json` 发现。
- 代理：环境变量 `HTTPS_PROXY`，默认 `http://127.0.0.1:10808`（国内直连 OpenAI 需要）。

不生图（只出网页大纲、只跑派生）不需要任何凭据。

---

## 怎么用

装上后，直接对 Claude Code 说：

> 帮我做一套「给中学老师讲 AI 工具」的分享 PPT，大概 30 分钟。

它会**先访谈**（不会一上来就生图），带你走完四阶段。关键节点你只需做两个确认：**网页大纲文字定稿**、**样张风格确认**。之后批量出图、装配交付。

改字迭代：改网页大纲那一页 → 重派生 → `gen_deck.py --only <页id> --force` 只重生那一页。

---

## 版式与风格

**版式**：每页 `<section data-layout="...">` 选一个键，脚本据此套用过验的构图公式。内置 ~20 种：`cover` / `divider` / `transition` / `big-idea` / `stats` / `bullets` / `chips` / `cards` / `steps` / `funnel` / `quadrant` / `table` / `list` / `persona` / `kol`（真人锁脸）等。完整表见 [`references/outline-schema.md`](references/outline-schema.md)。

**风格**：改大纲顶部 `#deck-config` 的 `style` 槽位即可全局换肤 —— `mode`(明/暗)、`accent`(强调色 hex)、`scene_domain`(场景域)、`material`(材质氛围)、`tone_words`(气质)。默认黑金 editorial。换风格怎么改、真人锁脸模板、中文渲染规则见 [`references/prompt-cookbook.md`](references/prompt-cookbook.md)。

> ⚠️ 每套 deck 批量出图前必过**样张门**：先出 1–2 张代表页确认风格，再全量。"高级感/纯图"这类词有歧义，样张是唯一消歧手段。

---

## 产出

- **网页大纲** `outline.html` —— 网页/纯图双模式，可发链接给人审文字。
- **纯图 PPTX** —— 全幅 16:9，可直接投屏演讲。
- **自包含内联 HTML** —— 图片压进单文件，离线可开、聊天可发。

---

## 文件结构

```
deck-studio/
├── SKILL.md                        # skill 本体：四阶段 + 六条硬性纪律
├── assets/
│   └── outline-template.html       # 网页大纲母版（拷走填内容）
├── references/
│   ├── interview.md                # ① 访谈清单 + 主线结构模板
│   ├── outline-schema.md           # 大纲 <section data-*> 结构 + 版式键表
│   ├── prompt-cookbook.md          # STYLE 块 / 版式公式 / 锁脸 / 换风格 / 文字规则
│   └── pitfalls.md                 # 规则出处、API 约束、唯一权威源纪律、体积与红线
└── scripts/
    ├── outline_to_deck.py          # ③ 大纲 HTML → deck.json（核心派生）
    ├── gen_deck.py                 # ④ deck.json → 4K 整图（GPT Image 2，并发/缓存/锁脸）
    ├── contact_sheet.py            # QC 拼图
    ├── assemble_pptx.py            # 图 → 全幅 16:9 PPTX
    └── inline_html.py              # 图 → 自包含内联 HTML
```

---

## 沉淀来源

这套流程来自张拼拼·XNTJ 的日常实战 —— 写了十七八年 PPT、当过腾讯内部 PPT 讲师，如今做课件、提案全走这条产线。**EP0061 视频**完整讲了这个方法：

→ [xntj.tv/ep/live-ep0061](https://xntj.tv/ep/live-ep0061/)

---

## License

MIT —— 用、改、商用都可以，credit 张拼拼·XNTJ 即可。
