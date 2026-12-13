# Blender 组件库与特写

本地库按 Blender 5.2.5 LTS 验证。适用于 Blender 中的科普器械、机械拆解、导航与历史道具。模型为可编辑的视觉示意，竹简留白待排字，罗盘为现代风格。讲特定时代时根据文物资料重做形制、文字和刻度。

## 选择入口

- **已有场景，拖入成品**。打开 [StoryKit.blend](../assets/library/StoryKit.blend) 可在资产浏览器的当前文件中浏览。也可在新工程用“文件 → 追加”从该文件的 Collection、Object、Material 中选取。完整组件选 Collection，标准件选 Object。需要独立修改时追加本地数据，区别于引用外部库或只移动一个集合实例。不要把演示场地和摄像机追加到镜头中。
- **重复取用**。若用户要在 Blender 偏好设置中注册，选择含 `StoryKit.blend` 和 `blender_assets.cats.txt` 的 `assets/library/` 目录。两文件一起移动。常用材质与重复部件可用 Append (Reuse Data)。需要独立改色时复制相应材质。默认无需修改用户偏好。
- **按题材改造**。新建 `relief`、`earth` 项目自带 `storykit/`。其他项目只需将 [storykit](../assets/storykit) 复制到项目中。使用本地副本能把模型和材质固定在同一版本。库内预制资产是特写档，切换精度需按下文重新构建。
- **只需静帧或审查**。直接运行下方静帧命令。只在新的绝对路径输出。无需音乐、时间线、Chrome 或视频编码器。

## 从镜头反推细节

| 对象 | 取用键 | 特写检查 |
|---|---|---|
| 航海罗盘 | compass | 指针轴与表盘共心，刻度不被软箱高光淹没。转动 needle 控件的局部 Z 轴 |
| 双齿轮 | drive | 操作空物体 `Wheel · 32T`（input）的局部 Z 角，`Pinion · 20T`（output）自动按 −32/20 跟转，改变齿数后要同步中心距与相位 |
| 环形涡轮 | rotor | 转动 impeller 的 Z 轴，检查弯扭叶片与外壳径向间隙 |
| 竹简 | bamboo | 纹理沿简片长边，字排在平展区，避开编绳和卷边 |
| 标准件 | ring、disk、box、lathe、gear、socket_screw | 环、盘、方块、旋转剖面、齿轮、内六角螺钉头。多数以几何中心定位，lathe 保留剖面的 Z 值 |
| 表面 | walnut、brass、steel、lacquer、paper、ceramic、rubber、enamel | 胡桃木、拉丝黄铜、精磨钢、朱漆、纤维纸、青釉、深色橡胶、深蓝珐琅 |
| 灯光 | soft、edge | 柔光看色相与读数，冷暖轮廓光看金属倒角和物体分离。按主物半径配灯距、光源面积和功率 |

多个集合从同一位置追加时，各自的根默认都在世界原点。例如齿轮和竹简同场，将 `Bamboo · bound manuscript` 根对象的 X 坐标设为 2.6 BU 可将它们分开。旋转齿轮时选空物体，直接转 Involute 网格会使螺钉与轮体脱离。小轮的初始角为 171°，大轮从零转到 30° 时小轮读数应为 123°。罗盘和涡轮分别选 `Needle · change Z bearing` 和 `Impeller · rotate Z`。

近景用 `hero`，中景或频繁重复件用 `standard`，布局和远景用 `draft`。优先看交付尺寸下的轮廓、接触面和分组，再决定是否增加微纹。细刻度、拉丝和木纹缩小时若有摩尔纹，先放大纹理间距或降低凹凸与粗糙度起伏。检查同机位全景、掠射光特写和最难的动作姿态。发现高光盖字时先转灯位，保留其他金属的反射。三档会改变轮廓采样，啮合件用实际档位复测。

## 在已有模型脚本中使用

下面的 `root` 是项目绝对路径的 Path。Z 轴向上，1 BU 为场景单位，整件宽约 2 BU。需要精确尺度时先依据原型尺寸换算。脚本不清空场景或改视图。已有照明时省略最后两行。

```python
import sys, bpy
sys.dont_write_bytecode = True
sys.path.insert(0, str(root))
import storykit as kit

def group(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c

level = 'standard'
m = kit.palette(level)
m['enamel'] = kit.finish('enamel', tint='#123f59', detail=level, seed=4)
props = group('Transmission')
body = kit.build('drive', props, materials=m, detail=level)
input_wheel = next(o for o in props.objects if o.get('story_control') == 'input')
input_wheel.rotation_euler.z = .32
lights = group('Lighting')
kit.rig(lights, style='soft', radius=1.2, target=(0, 0, .15))
```

- 材质使用局部坐标，无外部贴图。木纹和拉丝沿本地 X，先应用非均匀缩放。纹理以 1 BU 为参考，宽 4 BU 的道具希望保持近似相对密度时可用 `scale=.25`。使用固定 `seed` 区分相邻木板，运动中保持不变。按镜头共享 palette，重复部件优先共享网格。
- `kit.ring('Bezel', .50, .41, .08, m['brass'], collection=props, bevel=.004, detail=level)` 依次使用外半径、内半径和厚度。其他参数见 [parts.py](../assets/storykit/parts.py)。`lathe` 传入半径大于零、按轮廓顺序排列的闭合剖面，避免相交。
- 平行轴外齿轮同模数，右轮在左轮的 +X 方向，中心距为模数 × 两轮齿数之和 ÷ 2。独立搭建时右轮的局部角度取 `kit.gear_angles(theta, 32, 20)`，theta 是左轮弧度。用 `kit.validate_mesh_pair(32, 20, .04, detail=level, phases=48)` 查看 intersections。采样使用倒角前的齿面。小齿数未实现根切，8/24 组合能检出干涉。优先用两轮均不少于 18 齿的组合并实测。采样无法保证连续无干涉，模型不作加工依据。

## 静帧、重建与复检

`K` 为 skill 目录，`WORK` 为新工作目录。仅运行审阅过的本地脚本。下列命令都只输出静态资源。第二条重建整套资产，约 20 张单图。检查器会在独立进程中重开文件、检查分类与预览，再对三档重建模型进行法线方向、封闭性、退化面、落地高度、齿轮传动与干涉采样检查。字形不作为实体校验，重复件按共享网格与修改器参数抽一次，装配接缝和整体美感仍需看图。

```bash
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$K/scripts/library.py" -- --out "$WORK/look" --only compass drive --size 720 --samples 16 --detail standard
"$B" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$K/scripts/library.py" -- --out "$WORK/library" --size 1080 --samples 64
"$B" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$K/scripts/library_check.py" -- --blend "$WORK/library/StoryKit.blend" --report "$WORK/inspection.json"
```

木雕静帧取样方法见[立体镜头与材质拟音](atelier.md)。复用已经生成的镜头时，模型、组件源码、材质或灯光变动都要新建渲染版本。

## 设计参考

按 [Poly Haven 模型标准](https://docs.polyhaven.com/en/technical-standards/models) 优先处理轮廓、倒角与独立道具集合。参考 [Blender Studio 的资产流程](https://studio.blender.org/tools/addons/asset_pipeline) 把道具与镜头拆开，按 [Blender 资产浏览器手册](https://docs.blender.org/manual/en/4.4/editors/asset_browser.html) 区分追加与数据复用。这里的模型、程序材质和灯光为本地构建，没有打包第三方资产或要求安装插件。
