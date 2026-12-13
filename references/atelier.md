# 立体镜头与材质拟音

**正式视频和视频草稿均限 120–300 秒，含两端。** 短样例只研究分镜、材质静帧与排表，禁止导出短视频。使用 Codex 编写和检查项目脚本，Blender 渲染几何、材质和摄影机，Canvas 叠字，FFmpeg 合成。

## 复用三维组件

参考[组件库与特写](storykit.md)。新建 `earth` 或 `relief` 工程时，`studio.py` 会带入独立的 `storykit/` 源码，后续编辑保留在项目内。场景已有地球贴图、灯光或色彩管理时按需引入材质、单件或组件，不要直接切换整套摄影棚。木雕用新版表面材质和局部镶嵌，五组配色、镜头帧数和位置不变。

## 地球案例

以下命令在新的绝对路径复现完整案例，适用于可调用 Blender 5 和 Chrome 的本机环境。复用已经开始的工程前先核对目录，不覆盖用户文件。该案例在 4:3 画面内使用 800 张三维帧、程序动画和 46 条字幕，时长 128 秒。

```bash
B=/Applications/Blender.app/Contents/MacOS/Blender
P="$WORK/earth-v1"
python3 -B "$K/scripts/studio.py" init "$P" --example earth
python3 -B "$K/scripts/studio.py" check "$P"
"$B" -b --factory-startup --python-exit-code 1 -P "$P/planet.py" -- "$P" --proof
# 看过 proof 中的星球、月球和海洋构图后再执行
"$B" -b --factory-startup --python-exit-code 1 -P "$P/planet.py" -- "$P"
python3 -B "$K/scripts/studio.py" render "$P" --boards --out "$P/boards"
python3 -B "$K/scripts/studio.py" render "$P" --out "$P/final"
```

`planet.py` 渲染 1–800 号镜头素材，生成带贴图的 planet.blend。此案例的 `--start` 和 `--end` 都是从 1 起算且包含端点，已有的 JPG 默认跳过。修改模型或贴图后另开版本目录，防止新旧帧混用。`story.json` 中的 a、b 选择三维帧段或程序场景的起止进度，`scene.js` 负责绘图与时钟。更改时长时同步改动倒计时的起止帧、滴答音效和资料说明。阅读项目 sources.md 查时间基数和资料。在 2 分 08 秒的示例中，时间换算与片内剪辑秒数分开，片尾 171 帧的倒计时从项目第 3550 帧走到 3721 帧前一帧。

## 1. 先对照材质小样

按[引擎说明](engine.md)准备依赖，另需 Blender 5。设 `K` 为本技能目录、`WORK` 为获准的工作目录，均用绝对路径。下面使用本机应用路径。只执行自己写过或审阅过的脚本。

```bash
B=/Applications/Blender.app/Contents/MacOS/Blender
S="$WORK/relief-study-v1"
P="$WORK/bird-v1"
"$B" --version
python3 -B "$K/scripts/studio.py" init "$S" --example relief
python3 -B "$K/scripts/studio.py" check "$S" --study
python3 -B "$K/scripts/studio.py" plan "$S"
for v in 1 2 3 4 5
do
  "$B" -b --factory-startup --python-exit-code 1 -P "$S/model.py" -- "$S" --preview --style "$v" || break
done
```

只比较木雕局部与全景时，在生成 plan 后直接运行下面一条。输出到 `still-1/`，按 Blender 帧号指定，首帧为 1。各版本同机位、同采样，不覆盖已生成的静帧。

```bash
"$B" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S/model.py" -- "$S" --still 33 297 --samples 20
```

并排看 `proof-1/000297.png` 至 `proof-5/000297.png`，比较同一机位的木纹、铜边高光和前后层次。第 1 版另有动作静帧。样例固定为 4:3、30 fps、320 帧，几何与运镜仅供研究。新选题在自己的模型上重做几版，同机位每次只改一项，再看近景和全景能否同时认清主体。

`check --study` 只检查数据，`plan` 写完整时间表，`render --boards` 只出静态分镜和附属文件。使用 `sequence` 时连静态分镜也会预检所用的全部 PNG，零散的 `proof-*` 不能充当完整帧序列。开场对比只用静态分镜，如 `render "$P" --boards --hook --variant B`，项目需定义 `hookB`。

## 2. 用新题材排完整分镜

```bash
python3 -B "$K/scripts/studio.py" init "$P" --example relief
```

在新项目中重写 `story.json` 和 `model.py`。例如“转动一只齿轮，木鸟怎么扇动翅膀？”按 90 BPM 设计 192 拍，共 128 秒，30 fps 下共 3840 帧。每组拆成若干镜，按动作分配拍数，避免循环短样例凑时长。

| 计划时段 | 拍数 | 物件与镜头 | 可听落点 |
| --- | ---: | --- | --- |
| 0–8 秒 | 12 | 翅尖先动，镜头移到封闭的木盒 | 留出前奏 |
| 8–24 秒 | 24 | 打开盒盖，齿轮入槽，插销固定 | 木轮重，铜销轻 |
| 24–56 秒 | 48 | 俯看两轮啮合，用标记追踪转向 | 首次咬合 |
| 56–88 秒 | 48 | 侧看偏心销绕圈，连杆往复 | 换向轻响 |
| 88–112 秒 | 36 | 跟随连杆抬起翅根，切回整只鸟 | 翼片轻擦 |
| 112–128 秒 | 24 | 连续展示一圈传动，停在展开的翅膀 | 收尾留静 |

下例摘取第 3 镜，前两镜共 12 拍。把该镜放入完整的 `shots`，事件放入项目顶层 `events`。

```json
{
  "style": "atelier", "ratio": "4:3", "fps": 30,
  "audio": {"music":"reference", "fx":false, "foley":true},
  "shots": [
    {"visual":"sequence", "folder":"plates", "section":2, "chapter":"拆解",
     "heading":"入槽", "beats":6, "caption":"木轮落进槽里，铜销锁住轮轴。", "focus":"铜销"}
  ],
  "events": [
    {"id":"gear", "beat":14, "material":"wood", "weight":0.72, "pan":-0.35},
    {"id":"pin", "beat":15.5, "material":"brass", "weight":0.27, "pan":0.23, "gain":0.9}
  ]
}
```

- 每镜用 `beats` 或 `seconds`。相邻镜共用 `section` 可合并进度节点。横屏 1–5 个汉字的标题默认左侧竖排，`vertical:false` 改横排。竖排标题下的印章 `seal` 至多两字。底部给两行字幕留白，`focus` 必须出现在 `caption` 中。顶层 `progress:false` 隐藏进度条。
- 每次接触指定唯一 `id`，二选一填写从零起的全片 `beat` 或整数 `frame`。小数拍在相邻实测拍点间插值。本例的强拍节奏从前奏开始，按生成的 `plan.json` 取帧。上例木轮在项目帧 260、Blender 帧 261、48 kHz 采样点 416000 接触，铜销在项目帧 290 接触。
- `material` 可用 `wood / brass / paper / glass`。先用 `weight` 0–1 定轻重，再用 `pan` −1 至 1 匹配画面左右，最后微调 `gain`，默认 1，0 静音，上限 2。合成拟音随接触短暂压低配乐，密集事件自动衰减。关闭物件拟音用 `audio.foley:false`，`audio.fx` 单独控制镜头音效。保留指定原曲，旁白用完整的 `audio.voice`。

## 3. 让模型和声音读同一张表

保留样例的命令行接口、帧序列和版本校验。按新项目重写固定帧数断言、物件分组、相机关键帧、预览取帧与文件名。用 `plan.json` 的 `frames`、`fps` 和 `shots` 控制全片。每个物件组用空物体做父级，按事件 `id` 取落点。重复动作给每次接触独立编号，映射到同一物件。

木轮要有厚度、倒角和轴孔。用物体坐标固定木纹，铜销调金属度与粗糙度，侧光照出接触阴影。轮轴固定在孔心，啮合轮按齿数比反向转动，连杆两端始终贴住销轴。沿用样例的 `key` 函数时传项目帧，函数内部加 1。可在落点前 7 帧靠近，前 2 帧减小间隙，接触后 2 帧轻弹，5 帧回稳。硬锁止件保持贴合。

```bash
python3 -B "$K/scripts/studio.py" check "$P"
python3 -B "$K/scripts/studio.py" plan "$P"
"$B" -b --factory-startup --python-exit-code 1 -P "$P/model.py" -- "$P" --preview --style 1
```

选好小样再跑完整序列。以下假设选第 1 版。项目帧 `n` 对应 `plates/` 中六位编号的 `n + 1 + plateOffset` 号 PNG，偏移默认 0。画幅与项目一致。Blender 已完成运镜，`sequence` 不再叠加节拍推镜。

```bash
"$B" -b --factory-startup --python-exit-code 1 -P "$P/model.py" -- "$P" --style 1 --samples 8
python3 -B "$K/scripts/studio.py" render "$P" --boards --out "$P/boards-v1"
```

分批渲染时，在 Blender 命令末尾追加 `--start 0 --end 960`，覆盖项目帧 0–959，下一批从 960 开始。全部批次完成后再生成分镜。续跑保持模型、计划、样式、采样数与 Blender 版本一致。改动后换新项目目录重新出表与渲染，保留旧版 `plan.json` 和 `plates/render.json`。

## 4. 合成与验收

看完各页 `board*.jpg`，用 `contacts.tsv` 核对物件、镜号、拍点、帧号和采样点。修改后换空目录。最后一条命令只适用于默认配乐、无旁白、48 kHz AAC 的成片。

```bash
OUT="$P/final-v1"
python3 -B "$K/scripts/studio.py" render "$P" --out "$OUT"
python3 -B "$K/scripts/duration.py" "$OUT/film.mp4"
python3 -B "$K/scripts/event_sheet.py" "$OUT/film.mp4" --timeline "$OUT/timeline.json" --limit 12 --out "$OUT/events.jpg"
python3 -B "$K/scripts/inspect_video.py" "$OUT/film.mp4" --out "$P/qa-v1"
python3 -B "$K/scripts/sound_qa.py" "$OUT/film.mp4"
```

对照事件前 4 帧、接触帧、后 3 帧和后 8 帧，检查悬空、穿插、遮字和反弹。事件图同帧只选最重的一项，其余按表回看。核对 `report.json` 的 `durationCheck`、`beatSync`、`audio.foley` 和警告。音轨检查只抽测开头、中段、结尾，正偏移表示成片声音较目标混音晚。仍须完整看片、抽听轻重与声像、静音核对因果。交付视频、封面、字幕、可编辑项目和素材来源。
