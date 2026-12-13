# Story Motion · 故事动画工坊

把一个中文选题做成可编辑的短视频。用 Codex 写分镜，用 Canvas 画图解，用 Blender 做三维镜头，再让画面、字幕和声音共用一条时间线。也可以只做静帧，或直接在 Blender 中取用组件。

[安装](#安装) · [第一张分镜](#第一张分镜) · [三维组件](#三维组件) · [完整成片](#完整成片) · [配乐与旁白](#配乐与旁白) · [常见问题](#常见问题)

![鲸落示例的六镜分镜，从鲸体下沉到深海生态群落](docs/whale.jpg)

上图是 `whale` 示例直接导出的分镜。六个镜头共约 13.82 秒，可以先在本机跑通这张图，再决定是否需要 Blender。

## 适合做什么

| 想做的事 | 从哪里开始 | 会得到什么 |
| --- | --- | --- |
| 科普、冷知识、人物故事 | [科普镜头](references/explain.md) · [导演手册](references/direction.md) | 选题、开场 A/B、分镜、字幕与来源 |
| 二维动画和实拍混剪 | [画面与时间线](references/engine.md) | 可编辑的 JSON、JavaScript 场景和逐镜预览 |
| 器物拆解和立体演示 | [组件手册](references/storykit.md) · [木雕案例](references/atelier.md) | Blender 模型、材质、灯光、静帧与装配事件 |
| 合成与检查 | [导出与验收](references/engine.md#声音与验收) | MP4、SRT、封面、分镜图、音画与帧率报告 |

**时长规则**　视频成片和动态草稿均为 **120–300 秒**。短样例只用于学习、数据校验和静态预览。新项目默认 60 fps，模板保留各自的帧率。支持 9∶16、16∶9、4∶3、1∶1、4∶5，两个 Blender 示例的原始构图为 4∶3。

## 安装

### 给 Codex 使用

在终端中执行以下命令，把整个仓库装为一个用户级 Skill。已装过同名版本时，先确认本地改动和自备素材，避免混用两个副本。

```bash
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/TGwind/story-motion.git "$HOME/.agents/skills/story-motion"
cd "$HOME/.agents/skills/story-motion"
```

在 Codex 里输入 `$story-motion` 调用。若列表尚未出现，重新启动 Codex。项目级安装方式见 [Codex Skills 文档](https://developers.openai.com/codex/skills)。只用脚本时，克隆到任意目录并进入仓库根目录即可。

可以直接尝试以下请求。

> 用 $story-motion 做一期《为什么钟摆能计时？》。先给两个开场和六张分镜，标出每条结论的依据，暂时不出视频。

> 用 $story-motion 做一张双齿轮传动的特写。黄铜大轮带动钢制小轮，检查啮合和金属反光，保留可编辑模型。

### 准备运行环境

本仓库的脚本在 macOS 上验证。命令以 Bash 或 Zsh 为例。Canvas 分镜需要 Python 3.9+、NumPy、Pillow、Playwright 和浏览器。完整导出和媒体分析还需要 SciPy、带 libx264 与 AAC 的 FFmpeg 和 ffprobe。场景使用中文字体，请确保系统能正常显示中文。

```bash
# 在仓库根目录执行，后面的示例沿用 K 和 WORK
K="$PWD"
WORK="$(mktemp -d)"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

- macOS 已安装 Google Chrome 时会优先使用它。否则执行 `python -m playwright install chromium`，或用 `STORY_CHROME` 指定浏览器可执行文件的绝对路径。
- 导出前运行 `ffmpeg -version` 和 `ffprobe -version`。macOS 使用 Homebrew 时可用 `brew install ffmpeg`。
- 仅使用 Blender 资产库时，直接打开 [StoryKit.blend](assets/library/StoryKit.blend) 即可，不需要 Python 虚拟环境或浏览器。组件在 Blender 5.2.5 LTS 上验证。
- 运行命令的 Python 需要能找到依赖。若从 Codex 调用时找不到包，可指定仓库内的 `.venv/bin/python`。脚本本地渲染，无需额外模型权重或云渲染密钥。

## 第一张分镜

保持上节的终端和虚拟环境。下面只生成分镜和附属文件，不编码视频。`WORK` 默认是临时目录，需要长期保存时改用自己的工作目录。

```bash
P="$WORK/whale"
python -B "$K/scripts/studio.py" init "$P" --example whale
python -B "$K/scripts/studio.py" check "$P" --study
python -B "$K/scripts/studio.py" render "$P" --boards --out "$P/boards"
```

看到 `829` 帧、`26` 拍后，打开 `$P/boards/board.jpg`。同目录还有 `cover.jpg`、`captions.srt`、`timeline.json` 和 `report.json`。修改项目中的 `story.json` 就能调整文字、焦点和节奏，修改 `scene.js` 可以调整画面。改完用新的 `--out` 目录重跑。

想试另一个开场，可以只画 B 版的第一镜。

```bash
python -B "$K/scripts/studio.py" render "$P" --boards --hook --variant B --out "$P/hook-b"
```

| `--example` | 示例 | 帧率 | 用途 |
| --- | --- | --- | --- |
| `whale` | 鲸落 | 60 | 六镜科普，练习尺度转换与连续运动 |
| `actors` | [一枚铜钱](docs/actors.jpg) | 30 | 人物表演、打光和寓言叙事 |
| `relief` | 一盘山水 | 30 | 木雕拼装、铜丝镶嵌和接触拟音 |
| `earth` | 地球的一天 | 30 | 128 秒完整示例，含 46 条分镜与 800 张待渲染的三维素材帧 |

前三个是短样例。自定义镜头可以使用 `seconds` 或 `beats` 其中一个。字幕高亮词 `focus` 须出现在 `caption` 中。项目帧从 0 开始，Blender 帧从 1 开始。

## 三维组件

[资产库](assets/library/) 包含 4 组道具、6 种标准件、8 种程序材质和 2 套灯光。打开文件后可在资产浏览器的“当前文件”中查看。要在其他工程里编辑，可通过“文件 → 追加”取用 Collection、Object 或 Material。移动时保留同目录的 `blender_assets.cats.txt`。

<details>
<summary>展开查看全部 20 项资产</summary>

![罗盘、齿轮、涡轮、竹简、标准件、材质球及两套灯光](docs/storykit.jpg)

</details>

例如追加双齿轮组后，让空物体 `Wheel · 32T` 绕局部 Z 轴转 30°，`Pinion · 20T` 就会反向转 48°。齿轮采用示意齿形，小齿数可能发生干涉。镜头特写前可先做[啮合采样和三档模型检查](references/storykit.md)。

仅看木雕材质，可用下列命令渲染两张静帧。其他系统将 `B` 换成实际 Blender 可执行文件路径。

```bash
B=/Applications/Blender.app/Contents/MacOS/Blender
S="$WORK/relief"
python -B "$K/scripts/studio.py" init "$S" --example relief
python -B "$K/scripts/studio.py" plan "$S"
"$B" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S/model.py" -- "$S" --still 33 297 --samples 20
```

输出位于 `$S/still-1/`。用 `--style 2` 到 `--style 5` 试其他配色。新建的三维项目会带入可独立修改的 `storykit/` 源码。

## 完整成片

`earth` 已经有完整时间线。沿用上节的 `B` 变量指向 Blender。下面先验证时长和构图。确认贴图、相机和光照后，再运行第二组命令。

```bash
E="$WORK/earth"
python -B "$K/scripts/studio.py" init "$E" --example earth
python -B "$K/scripts/studio.py" check "$E"
"$B" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$E/planet.py" -- "$E" --proof
```

完整渲染会生成 800 张三维素材帧，再合成 3,840 帧成片。耗时和磁盘占用取决于设备，建议把 `WORK` 设为可长期保留的本地目录。只试分镜可停在上一节。

```bash
"$B" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$E/planet.py" -- "$E"
python -B "$K/scripts/studio.py" render "$E" --boards --out "$E/boards"
python -B "$K/scripts/studio.py" render "$E" --out "$E/final"
python -B "$K/scripts/cadence.py" "$E/final/film.mp4" --fps 30
python -B "$K/scripts/sound_qa.py" "$E/final/film.mp4"
```

`$E/final/` 里包含 `film.mp4`、字幕、封面、分镜图、时间线、拟音落点表和验收报告。操作只在本地完成，不会自动发布。

## 配乐与旁白

公开版按两份节拍表合成示范配乐，**不含参考视频的录音**。`audio.music` 为 `auto` 时根据顶层 `genre` 选择。科普、冷知识用 `calm`，人物传奇、历史传奇用 `reference`。可显式指定其一。内置音效支持木头、黄铜、纸张和玻璃。

使用自己的音乐时，把有权使用的文件放入项目目录，在 `story.json` 合并以下字段。只有音乐时删除 `voice` 字段。

```json
{
  "bpm": 100,
  "audio": {
    "music": "music.wav",
    "offset": 0,
    "voice": "voice.wav",
    "fx": false
  }
}
```

示例中的 100 需换成实际 BPM。外部文件不会自动套用内置节拍表，已有 `events` 需按新配乐把 `beat` 改为实际的整数 `frame`。有旁白时背景音乐会自动压低。只关音乐用 `"music": "none"`，完全无声给渲染命令加 `--silent`。更多字段见[配乐与卡点](references/engine.md#默认配乐与卡点)。

## 常见问题

| 现象 | 处理方法 |
| --- | --- |
| 提示时长不在 2–5 分钟内 | 短样例用 `check --study` 和 `render --boards`。输出 MP4 前先写完整脚本 |
| 提示目录或计划已存在 | `init` 使用新目录，`plan` 不覆盖旧计划，`render` 换新的 `--out` |
| 缺少项目帧 | 三维预览图只覆盖少数机位。合成前按[三维手册](references/atelier.md)生成完整序列 |
| 中文变成方框 | 安装中文字体后重新启动浏览器进程 |
| 画面卡顿或声音偏移 | 用 `cadence.py` 检查显示时间戳与低运动区间。无旁白且使用默认配乐时再用 `sound_qa.py` 检查同步 |

## 素材与说明

- 地球底图来自 NASA Earth Observatory 的 [Blue Marble, Next Generation](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/base-topography-bathymetry/)。详见[示例来源](assets/planet/sources.md)与 [NASA 媒体使用说明](https://www.nasa.gov/nasa-brand-center/images-and-media/)。
- 三维组件由本仓库的 [Blender 脚本](assets/storykit/) 构建，属于视觉演示模型。外来图片、字体、配乐与旁白的使用条件需分别核实。
- 自定义的 `scene.js`、Blender Python 和项目路径会在本地使用。只运行自己创建或已审阅的项目。
