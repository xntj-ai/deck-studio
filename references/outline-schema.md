# 大纲 HTML Schema — 文字的唯一权威源

`outline_to_deck.py` 按本规范解析 `assets/outline-template.html` 派生出的大纲，生成 `deck.json`。
**文字只活在大纲 HTML 里；`deck.json` 是派生物，永不手改。** 改文字 = 改这一个 HTML → 重跑派生 → 只重生变动页。

## 目录
1. 文件结构
2. deck-config 块
3. section 属性
4. section 内部内容
5. 版式键表（data-layout）
6. 派生 → prompt 的映射
7. 改字→重出图工作流

## 1. 文件结构

```
<script type="application/json" id="deck-config"> … </script>   ← deck 级配置
<div class="deck">
  <section class="slide" data-id data-layout …> … </section>     ← 每页一个
  …
</div>
```

页序 = section 在 DOM 中的先后。图片文件名 = `data-id`（`pptimg/<id>.png`），与 `deck.json` 的 slide id 一致。**重排页只改 section 顺序即可，不会像旧产线那样错位**（旧产线用 DOM 下标当图号，本 skill 用 `data-id` 解耦）。

## 2. deck-config 块

deck 级配置的唯一权威源。字段：

| 字段 | 说明 | 默认 |
|---|---|---|
| `title` | deck 标题（顶栏 + 浏览器标题） | — |
| `size` | 生图尺寸，宽高各须被 16 整除 | `3840x2160`（草稿 `2048x1152`） |
| `quality` | gpt-image-2 质量 | `high` |
| `workers` | 并发数 | `6` |
| `style` | 风格槽位对象（见下） | 黑金默认 |

`style` 槽位（详见 [prompt-cookbook.md](prompt-cookbook.md) §7）：`mode`(dark/light) · `accent_name` · `accent_hex` · `scene_domain`(全局主场景，无 data-bg 的页用它) · `material` · `tone_words`。

## 3. section 属性

| 属性 | 必填 | 说明 |
|---|---|---|
| `data-id` | 是 | 唯一页 id（`S01`/`K01`…）。决定页序 handle 与图片名，重复报错 |
| `data-layout` | 是 | 版式键（§5）。未知键回退通用版式并告警 |
| `data-kicker` | 否 | 小标签，中英混排是风格记号（`市场洞察 · MARKET`） |
| `data-bg` | 否 | 本页背景场景（英文，原样进 prompt）。不填用全局 `scene_domain` |
| `data-photo` | 否 | 锁脸照相对路径（相对大纲 HTML，如 `assets/name.jpg`）。仅 `kol` 页需要 |

## 4. section 内部内容

文字的实际载体，改文字只动这里：

| 元素 | 取值 | 用途 |
|---|---|---|
| `<h2 class="title">` | 页主标题 / 主张（≤14 字） | 几乎所有版式的核心文字 |
| `<p class="sub">` | 副标题 / 注解 / 数据来源 | 可选 |
| `<ul class="items"><li>` | 每条一个短语 | 列表型版式的条目；可写 `'值 — 说明'` 结构 |

`li` 文本原样进 prompt 的引号里，模型只画引号内的字——所以 `li` 就是"要渲染进画面的中文短语"，写成标签式短句（≤12 字），别写长句。

## 5. 版式键表（data-layout）

选键规则：先按页型（封面/分隔/转场/大主张/封底）定特殊页，其余内容页按"内容形态"选。

| key | 页型 | 用到的字段 | 渲染成 |
|---|---|---|---|
| `cover` | 封面 | title, sub, bg | 居中大标题 + 副题行 |
| `back-cover` | 封底 | title, sub, bg | 呼应封面的收尾页 |
| `divider` | 章节分隔 | kicker(章名), title(章标语), bg | 专属场景 + 章标语 |
| `transition` / `quote` | 转场金句 | title(金句), sub(注解), bg | 一句话金句页 |
| `big-idea` | 核心大主张 | title, items(3 支柱), bg | 光束 + 大标题 + 支柱 |
| `spotlight` | 机会/空位 | title(空位陈述), sub, items(我方主张) | 聚光空位 + 箭头 |
| `stats` | 数据 | title, items(3 数据), sub(来源) | 玻璃数据面板 |
| `bullets` / `points` | 论点 | title, items | 若干带线图标的要点 |
| `chips` | 关键词/心智 | items, sub | 横排标签 chips |
| `cards` | 支柱/卖点 | title, items(`标题 — 副句`) | 细长卡片 |
| `steps` / `flow` | 流程/路径 | items | 横向箭头流程 |
| `funnel` | 层级转化 | items | 递降漏斗 |
| `quadrant` | 象限/优先级 | items | 2×2 象限 |
| `two-col` | 两组对照 | items(取前 2) | 左右分栏 |
| `table` | 对应关系 | items(`行 — 值/值`) | 优雅表格 |
| `list` / `toc` | 目录/清单 | items | 编号纵列（自动加 01/02…） |
| `persona` | 人群画像 | items(`人群 · 规模 · 特征`) | 人群卡 |
| `kol` | 真人锁脸 | data-photo, kicker(标签), title(姓名), sub(身份), items[0](slogan) | 右人左字，走 `/images/edits` |
| `content` | 兜底 | title, items | 通用精致排布 |

版式不够用时：在大纲里先用最接近的 key，再在派生后于 `deck.json` 里手工微调该页 prompt（属例外，仅限个别页；批量样式仍走 schema）。或按 cookbook §4 语感在 `outline_to_deck.py` 加新 key。

## 6. 派生 → prompt 的映射

`outline_to_deck.py` 每页 prompt = `build_style(deck-config.style)` + 该 layout 的英文公式（填入 title/sub/items/bg/kicker）。公式骨架逐条对应 [prompt-cookbook.md](prompt-cookbook.md) §2–4 的过验原文。**改公式要在 cookbook 和 `outline_to_deck.py` 两处同步改**（这是脚本与文档之间唯一需人工对齐的点，内容文字则完全单源）。

自检：派生后先 `gen_deck.py deck.json --dry-run` 打印每页 prompt，肉眼过一遍再进样张门。

## 7. 改字→重出图工作流

```
改大纲 HTML 里那一页的文字/属性
python outline_to_deck.py outline.html          # 重新派生 deck.json（覆盖，安全）
python gen_deck.py deck.json --only S07 --force  # 只重生那一页（缓存跳过其余）
python inline_html.py deck.json outline.html     # 需要自包含 HTML 时刷新
```

永远单页增量，永不整片重跑（4K 一张 120–140s + 计费）。
