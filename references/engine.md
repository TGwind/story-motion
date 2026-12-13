# 本地引擎与字段

## 成片时长与实测

正式输出和视频草稿限定在 120–300 秒。180–450 个四分音符对应 90 BPM 下的 2–5 分钟。优先给结尾留展示时间。actors、whale 和 relief 是短场景，只可用 `check --study`、`plan` 或 `render --boards` 研究。扩写为完整选题后用 `check` 验证帧数再渲染。成片会再由 `duration.py` 逐帧解码计数，检查容器、音画时长、起点与视频帧率。视频边界严格按 120–300 秒，AAC 尾部可单独容许一个音频包的编码填充。

## 运行环境

需要 Python 3.9+、FFmpeg（含 libx264、AAC）、ffprobe。用 `python3 -B -c "import numpy, scipy, PIL, playwright.sync_api"` 检查依赖。联系表需要 Pillow 9.1+，分析用 NumPy 和 SciPy，配乐用 NumPy。无头渲染优先 macOS 的 Chrome，其次 Playwright Chromium，也可用 `STORY_CHROME` 指向实际浏览器可执行文件。浏览器仅用临时配置，页面资源限定为明确引用的本地文件。需要可显示目标语言的系统字体。无需模型权重、登录、API 密钥或在线素材库。

有环境缺口时先复用已有 Python 和浏览器。确有需要可在项目独立虚拟环境安装所缺依赖，说明下载和费用，不更改全局浏览器或长期关闭沙箱。普通沙箱拦截无头浏览器时按实际权限流程运行。程序只处理受信任的本地项目。

## 项目结构与时间

`init` 创建全新目录。选 `actors` 学习人物和灯光，选 `whale` 学习连续空间、细节和尺度转换。选 `relief` 学习 Blender 建模、镜头、落位和材质拟音，按[立体镜头手册](atelier.md)先生成帧序列。公开版样例按节拍表合成示范配乐，earth 为 128 秒的完整地球案例。主文件 `story.json` 为一条时间线，`scene.js` 为该项目自行编写的 Canvas 美术。只使用内置镜头时无需后者。素材路径相对项目目录，也可用绝对路径。复制后要保证外部文件仍可读。

例如下面是一段明确标注的教学示意。手写 JSON 时可直接在新目录保存，不用初始化样例。

```json
{
  "title": "迟到的两分钟",
  "ratio": "9:16", "fps": 30, "bpm": 90,
  "accent": "#ffcc78", "bg": ["#123344", "#081624"],
  "coverTime": 0.8, "audio": {"music": "reference", "fx": false},
  "hookB": {"heading": "时间花在哪儿？"},
  "shots": [
    {"visual":"type", "heading":"省下两分钟", "kicker":"示例", "beats":4, "caption":"两条路线，哪条更快？", "sfx":"tick"},
    {"visual":"route", "points":[[0,0.8,"家"],[0.48,0.1,"车站"],[1,0.75,"学校"]], "heading":"先看换乘", "beats":4, "caption":"近路要多等一班车。"},
    {"visual":"bars", "values":[["直达",8],["换乘",10]], "unit":"分", "heading":"把等车也算进去", "beats":4, "caption":"这次，直达省了两分钟。", "focus":"两分钟", "sfx":"chime"}
  ]
}
```

- 画幅支持 4:3、16:9、9:16、1:1、4:5，短边 1080，草稿短边 540（4:5 草稿为 544×680，保持比例和偶数尺寸）。帧率 12–60，新项目未填时取 60。每镜使用 `seconds` 或 `beats` 二选一，支持小数。按累计时间量化到帧，避免长片逐镜舍入误差。以 30 fps、90 BPM 为例，每拍 20 帧。节拍表会校正落点。有旁白时先对齐语句，再让镜头内动作落在拍点。
- 每个镜头的 `visual` 必填。可选 `kicker` 小标题、`heading` 大标题、`caption` 字幕、`focus` 字幕中要着色的原文、`accent` 强调色、`titleColor` 和 `sfx`。大标题单行，字幕限两行，可用 JSON 换行符手动指定语义断点；过长会报错。每条字幕跟随一个镜头。跨句保持同一动作时，用相邻镜头共用绝对时间 T。
- `hookB` 只替换第一个镜头的标题、副标题、字幕、高亮和画面名，不改时长。仅替换字幕时记得同步 focus，空字符串可清除。两个版本以 `--variant A` 或 `--variant B` 选择，`--boards --hook` 只做首镜静态预览。需要正式 A/B 时保持其余画面、音频、标题封面、投放条件不变。
- `coverTime` 是提取封面帧的秒数。实际发布需要另做竖版封面时按新比例重新构图。可给项目增加 `sources` 和每镜的 `claim`、`action`、`evidence` 等字段，记录证据和设计意图，不会自动显示在画面上。

## 画面与混剪

- `type` 用于很短的强调字。连续多屏大字不适合解释动作或证明结果。
- `bars` 处理 1–5 个非负数值，起点为零，保持输入顺序。连续比较同一组数据时把各镜的 scaleMax 设为同一个正数，防止缩放造成错误印象。可选 `emphasis` 是高亮序号，从 0 开始。检查名称、数值和单位。负数、误差区间等请改用专门图形。
- `route` 按 0–1 区域坐标依次绘制路径。用作逻辑或地理示意。真实地图需另备核实过的地理底图和边界。
- `{"visual":"media","file":"assets/demo.mp4","in":1.2,"seconds":3,"fit":"contain","zoom":0,"caption":"演示当前版本的操作"}`。本地静态 PNG、JPEG、WebP 和浏览器可解码的 MP4 等可按镜头交错排布。默认填满画布，`fit:"contain"` 保留完整画面。默认中心锚点 `anchor:[0.5,0.5]`；`zoom:0.04` 表示到镜尾放大 4%。视频从 in 秒开始按时间定位，长素材建议先截取到项目目录。源片声音不会自动并入。要保留人声或现场声，先裁出并对齐混音轨，作为下方旁白传入。若需要帧精确剪切或多轨复杂叠化，直接用 FFmpeg 等编辑器处理媒体段，再配合本引擎制作的图解。
- `sequence` 播放本地逐帧 PNG。可与其他镜头混剪，保持原始摄影机轨迹。全片设置 `style: "atelier"` 采用宋体章名、细线进度和克制的字幕强调，布局规则见[立体镜头手册](atelier.md)。
- 内置名称 type、bars、route、sequence 和 media 会优先处理，请为自定义镜头另起名字。自定义镜头在项目内实现 `window.drawScene = ({c,W,H,S,P,s,n,t,T,u,accent,gradient,glow,disk,ease,rnd,clamp,label})=>{ ...; return true }`，处理不了的镜头返回 false。c 是 Canvas 2D 上下文，W/H 是设计宽高，S 是短边。P 是项目，s 是当前镜头，n 是全片帧号，t 为镜内秒数，T 为全片秒数，u 从 0 到 1。使用 `rnd(固定编号)` 和时间计算粒子位置，避免 Date.now 或逐帧累加。联系表先跳帧再渲染，任意帧应能独立还原。文字层最后统一绘制。
- `window.actor(c,{x:W*.42,y:H*.68,h:S*.55,t,look:1,era:"ancient",role:"scholar",mood:"joy",action:"point",robe:"#235358",seed:3})`。x/y 是脚底中心，h 含帽高。look 为 1 或 -1。era 支持 ancient/modern，role 为 scholar/official/wanderer，mood 为 calm/worry/joy/shock，action 为 idle/walk/point/talk/bow。走路要同时驱动位置。伸手方向预留约 0.57h。更多人物按美术需求扩画。
- 竖屏字幕中心约在 78.5% 高度，横屏约 88.5%。不要把手、关键证据或小字放在底部。平台实际遮挡要另外核对。项目通过画框比例重排主体，不能仅把横屏裁成竖屏。

## Blender 分段素材与交错剪辑

可在顶层加入 `"frameSets":{"g":{"folder":"art","prefix":"g","extension":"jpg","digits":6,"count":800}}`，对应 `art/g000001.jpg` 到 `art/g000800.jpg`。序列从 1 开始，支持 JPG 或 PNG。这个模式可按需取用多个三维镜头。自定义镜头使用已编排好的帧段，禁止跨硬切插帧。物理动作按接触帧核对，粒子与光晕少量加入即可。

```js
window.drawScene = async ({c,W,H,s,u,plate})=>{
  if(s.visual!=="globe")return false
  const index=Math.round(s.a+(s.b-s.a)*u)
  c.drawImage(await plate("g",index),0,0,W,H)
  return true
}
```

`style: "atelier"` 适合深色背景的分章科普，可用相同的整数 `section` 跨多条字幕保持同一章号和玉色进度节点。画面可以延续，`heading` 使用简短中文将竖排，`chapter` 写章名，`seal` 可留空。自绘场景内也可自行排标题，此时不填 heading。没有预留竖排空间时用 `vertical:false`。浏览器按序输出，分镜、封面和正片均能独立取帧。导出后运行 `sound_qa.py` 检查无旁白的默认配乐合成片，详见[验收](atelier.md)。

## 默认配乐与卡点

- 公开版保留 `assets/beat.json` 和 `assets/calm.json` 两套节拍表。没有随库提供参考录音。默认合成模式会让打击声与表里的实际拍点对齐。`timeline.json` 中的 `musicSource` 为 `procedural`，`musicHash` 校验的是对应节拍表。
- 兼容已有的本地工程。只有 `assets/beat.m4a` 或 `assets/calm.m4a` 与对应节拍表的 SHA-256 完全匹配时，才会选用该录音并标为 `recording`。其他文件请放到项目里并通过 `audio.music` 引用。不要把新歌曲放到预设目录或沿用另一首歌的拍点。
- 顶层 `genre` 为科普、科普冷知识、冷知识、历史科普、知识科普、历史冷知识、原理讲解、explainer、science、trivia 时，省略 `audio.music` 或设为 `auto` 选 `calm`。人物传奇、历史传奇、legend、biography 选 `reference`。未分类沿用燃曲。显式 `calm`、`reference`、外部文件、`none` 或已开启的合成模式优先。旧模板内已写明曲目，改题时重设为 auto 并移去上一曲的 offset。两套混音均默认关闭额外镜头音效。
- `calm` 节拍约 112.9 BPM，按 0.53143 秒一拍、约 4.25 秒一句规划。首拍约 0.102 秒，116 秒处重新定相，超过 232.7 秒时按表循环。可按 256 拍约 136 秒设计科普镜头。详见[科普模式](explain.md)。
- `reference` 节拍约 90 BPM，192 拍约 128 秒。24 秒以内的素材研究默认从强拍 8.6737 秒开始，长片从零开始。约 5.86、6.35、6.76、7.24 秒可做连续动作，8.67 秒落主标题。`audio.offset` 选择节拍表的起点。换曲后先用 check 复核片长。
- 优先每镜 2–4 拍，复杂结论可多拍。纯 beats 项目内部切点在邻近 175 毫秒内吸附实测拍点，不移动片尾。使用秒数、素材或旁白时保留源时序，先用音乐节拍编排，再同步镜头内部。长片不要机械地每 20 帧重复，使用实际 cue。影片长度至少覆盖一个有效音乐重音。
- `window.drawScene` 可解构 `beat`，其中 index 从 0 计，age 为当前拍经过的秒，phase 为拍内进度，hit 为快速衰减的冲击，down 标记重拍或镜头开场，cut 标记该拍是否落在切点。用 hit 驱动实物、光影、数字的动作幅度，以 index 控制景别和出场。没有生效的拍点时 beat 可能为 null。内置的 pulse.js 同步运镜、放射线、扫光与文字强调。每镜可用 `pivot:[0.5,0.49]` 定中心、`drive:1` 定强度（0–1.35）、`steady:true` 保护静态图表和细小操作。别在关键数字上叠加高亮特效。验证触发帧、峰值帧和恢复帧。
- `timeline.json` 中 cues 保存时间、帧号、强度与重音，镜头含 pulseFrames。report 的 beatSync 记录切点距最近拍点的帧数，以及拍点对齐视频帧的最大舍入误差；不代表实测听感。纯节拍片若主要切点偏离超过一帧，复查是否有意切分。更换音轨时不可沿用原曲拍点。

## 声音与验收

`audio.music` 按上方规则自动选择。仅在用户明确要求时改为 none、本地音乐路径或 synth（合成模式另需 audio.useSynth 为 true）。外部音乐 `offset` 是跳过的开头秒数，短曲会交叉淡化循环。使用外部文件时，请按实际时间重排事件，使用整数 `frame` 代替 `beat`，避免套用内置拍点表。根据音乐实际听感设 BPM，检查节拍相位。可选 `audio.voice` 是从零秒开始的完整本地旁白，存在时背景音自动压低。过长旁白会报错。仅显式启用 audio.fx 后，每镜可设 hit、sweep、tick、chime、none；用 `audio.fx:false` 关闭上述镜头音效。物件拟音独立控制，有 events 时默认混入，`audio.foley:false` 可关闭。完全无音轨使用 `--silent`。首镜比较用静态分镜。镜头内的 `musicDipDb` 可设 0–18，使背景声暂时让位给物件拟音。单个 `events` 项设 `resonance` 为 `rumble` 可叠低沉回响，谨慎用于大型物体落位。

用 `plan` 将完整时间线与事件写入新的 plan.json，`check` 验证时长、时间线、字段和阅读速度。`render --boards` 和 `render --draft` 才会实际执行场景并检查文字宽度。默认目录为项目下 renders/模式-版本，重复渲染通过 `--out` 传入新的空目录。成片版含 film.mp4、cover.jpg、captions.srt、board.jpg、timeline.json 和 report.json。timeline 内部的 studio.invalid 是本地媒体路由，编辑原始 story.json 即可。

`inspect_video.py` 检查最多前 30 分钟，传入新的绝对输出目录。analysis.json 给出音量、长静止区间、黑帧、变化候选和节奏估计，sheet.jpg 为带时间码抽帧。仅在本地有匹配参考录音且省略 `--bpm` 时，命中完整 AAC 载荷后可自动读取对应拍点表，输出 `rhythm.source=reference_map`。其他媒体或转码版本才按波形估计，手动传 `--bpm` 强制按均匀网格估计。半速、倍速、弱拍和变速都可能误判。同背景内的局部动作可能不会触发变化候选，镜头数以分镜表为准。无预警也要看实际合成画面，特别检查例外画幅、字幕与图解重叠、剪切边缘、手机可读性和音画对应。

## 逐帧检查

```bash
python3 -B "$K/scripts/cadence.py" "$OUT/film.mp4" --fps 60
python3 -B "$K/scripts/sound_qa.py" "$OUT/film.mp4"
```

将 fps 换成项目预期值。第一条面向固定帧率的 MP4 导出，检查实际显示时戳、解码帧数、相邻亮度相同区间和连续 0.25 秒以上的低运动。第二条要求同目录有 timeline.json，内置配乐、无旁白、48 kHz AAC。对比音轨开头、中间和末段的时差。

若 regularPts 为假，核对预期帧率与编码。若画面周期性重复，先排查动画采样率和关键帧的取整方式，不能靠把 30 帧重复写成 60 帧修复。低运动只提示回看。读数时允许停稳。复杂镜头若时间轴正常却在目标设备上卡顿，可另导出降低分辨率与峰值码率的轻量版本再试。
