# 踩坑与约束 — 规则为什么长这样

provenance：本文纪律来自一份返工三轮才过验的纯图 deck，动摇某条纪律前先看这里。

## 目录

1. 唯一权威源纪律（deck-studio 的核心设计）
2. 样张门为什么是 MUST
3. gpt-image-2 API 约束
4. codex 免费通道 vs 直连 API
5. 审图纪律
6. 装配与体积
7. 真人页红线

## 1. 唯一权威源纪律

**文字只活在大纲 HTML 的 `<section class="page">`（网页版=手排富 HTML，纯图版=同 section 的 `data-title`/`data-sum`）；`deck.json` 是 `outline_to_deck.py` 的派生物，永不手改。** 改字流程：

```
改大纲 HTML 那一页的文字/属性
python outline_to_deck.py outline.html            # 重新派生 deck.json（覆盖，安全）
python gen_deck.py deck.json --only S07 --force   # 只重生变动页（其余命中缓存跳过）
python inline_html.py deck.json outline.html      # 需自包含 HTML 时刷新
```

- **永远单页增量，永不整片重跑**（4K 一张 120–140s + 计费）。`--only <id> --force` 是默认姿势。
- 这正是取代旧产线**"HTML 和 specs.py 双份誊抄"**坑的设计：旧产线文字要在两处手抄，改一处忘另一处必错位、必对不上；现在文字单源，图号用 `data-id` 解耦（重排页只改 section 顺序，不错位）。
- **唯一的例外手改点**：个别版式不够用时，可在派生后的 `deck.json` 手改**那一页的 prompt**——但这是例外，批量样式仍走大纲 schema + 公式（改公式记得文档↔脚本双写，见 prompt-cookbook §0）。
- 派生后先 `gen_deck.py deck.json --dry-run` 打印每页 prompt，肉眼过一遍再进样张门。

## 2. 样张门为什么是 MUST

三轮返工烧掉数小时，固化出的教训（去客户绑定后的骨架）：

- **v2**：AI 无字背景 + 字体 HTML 文字层 + 浏览器截图 → 被否"有网页感、排版有问题"。结论：**纯图 = 模型把整页含文字直接画出来**，不走 HTML 截图路线。
- **v3**：直接生图但黑底大字粗体 → 被否"字大 ≠ 设计感、字太粗太大、页面变少"。结论：**设计感 = 氛围底图 + 渐变 + 构图分区**；字号字重取中；拆页只多不少。
- **v4**：直接生图 + 艺术指导（STYLE 块）→ 过验。STYLE 块成默认基因。

根因两条：① 用户术语（"纯图/设计感/高级感"）有歧义，闷头按自己理解做整片；② 把旧结论（"AI 画不准真人脸"）当不可破约束，没花 1 次调用验证——实际 `/images/edits` 锁脸完全可行。
**所以：先出 1–2 张样张给用户确认再批量（`gen_deck.py --only <id1>,<id2>`），"AI 做不到 X" 要先验证再当约束。** `outline_to_deck.py` 结尾也提示 never batch before the gate。

## 3. gpt-image-2 API 约束

- `POST {base}/images/generations`，body `{"model":"gpt-image-2","prompt":…,"size":…,"quality":"high","n":1}`；返回 `data[0].b64_json`（偶尔给 `url`，两种都处理——`gen_deck.py` 已内建）。
- **尺寸两条规则**：① 宽高各须被 16 整除（`1920x1080` 会被拒）；② 总像素有最低预算——`1024x576` 返回 400 "below the minimum pixel budget"。4K 用 `3840x2160`，草稿用 `2048x1152`（过验最小档）。`load_config` 会拦不合规尺寸。
- 锁脸走 `POST /images/edits`（multipart，`image=` 本人照片 + 同参数）；`keep the EXACT face…re-create THIS SAME PERSON` 实测保得住本人。photo 存在的 slide 自动走 edits，不存在走 generations。
- **中文渲染强但非 100%**：短语/数字基本一字不差，仍偶发错字 → **逐页校对是流程必选项，不是可选项**。
- 节奏：4K 约 120–140s/张、8–11MB PNG；并发 5–6 稳（实测 10 路也没 429）；429/5xx 退避重试（脚本内建 4 次）。
- 凭据：env `OPENAI_API_KEY`/`OPENAI_BASE_URL` 优先，否则 `~/.claude/settings.local.json`（递归找 key）；国内必须走代理（env `HTTPS_PROXY`，默认 `http://127.0.0.1:10808`）。
- 依赖安装（本机 Python 被 uv 托管，PEP 668）：
  ```
  uv venv .venv && VIRTUAL_ENV=.venv uv pip install requests pillow python-pptx beautifulsoup4
  ```
  （`beautifulsoup4` 是 `outline_to_deck.py` 解析大纲用的，比只出图多一个。）
- **venv/工作目录别放 Temp 或 session scratchpad**：Windows 会清 Temp，venv 的 `.py` 源码被清后只剩 `__pycache__` 骨架——`import PIL` 仍成功（namespace 包假阳性），`from PIL import Image` 才报 `unknown location`。验证依赖要用 `from PIL import Image; from pptx import Presentation; import bs4`，别只 `import PIL`。

## 4. codex 免费通道 vs 直连 API

同引擎两条路，按预算/时限选：

| | codex-image skill（订阅额度） | 直连 API（本 skill 脚本） |
|---|---|---|
| 费用 | 免费 | 计费 |
| 并发 | 只能串行——起第二个 worker 会 hang、留孤儿 Codex.exe | 5–6 路稳 |
| 尺寸 | 提示性，实际只出 ~1672px 宽 | 真 4K 3840×2160 |
| 速度 | ~130s/张 | 明显更快（多路并发） |

终稿 4K/赶时间 → API；不赶时间的低成本草稿 → codex-image。codex 孤儿进程清理：`taskkill //F //IM Codex.exe`。

## 5. 审图纪律

- **4K 原图别 Read 进上下文**（单张 8–11MB，Request too large）；全片 QC 读 `contact_sheet.py` 生成的 contact sheet；单页细看先降采样到 ~1280–1500px JPG，一轮最多读 1 张大图。
- 审查机制挡图时（LIVE_MODE 下厨房场景/真人脸常被挡）：自己看不了就**把文件路径给用户打开，判断权交给用户**，别闷头卡住。
- 逐页校对五项：字正确 / 数字正确 / 版式符合 plan / 风格统一 / 字号不过大。
- 数据页（`stats`/`table`）的数字是硬伤高发区，重点核。

## 6. 装配与体积

- `assemble_pptx.py`：`slide_width=12192000, slide_height=6858000`（EMU，16:9），blank layout，`add_picture` 全幅；缺页/过小页补空白页并 exit 1（脚本已内建）。
- 体积预期：4K PNG ~7MB/页。客户嫌大再瘦身：`inline_html.py` 装配时 PNG→JPEG（默认 width 1600 / quality 85），体积约 1/6、观感几乎无损——自包含 HTML 走这条。PPTX 想瘦身同理先转一页给用户比对。
- 交付到云盘/挂载盘时留意大文件复制时间。

## 7. 真人页红线

- 没本人照片不画真人；无照时用代表性模特并显式写 `NOT a real celebrity, NOT any real person's face`。
- 低清原照（<300px）锁脸效果明显弱，先要高清照，实在没有就预处理放大（prompt-cookbook §6）。
- 名人肖像/授权合规是用户与客户的责任，交付前提醒一句即可。
