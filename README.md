# 观星者 · Twinkle Duet V8

完整解压后双击 **Play.cmd**。Windows x64 版已附 Godot 4.7.2 和导入好的美术、音频，不需要另装编辑器。请保留文件夹结构。

## 玩一局

| 按键 | 功能 |
| --- | --- |
| ← → | 选择左侧 Aqua 或右侧 Rose |
| ↑ ↓ | 切换 EASY 简化谱面或 FULL 完整谱面 |
| − / = | 以 10 毫秒为单位微调判定偏移 |
| Enter | 开始或在结算后重玩 |
| D F J K 或 ← ↓ ↑ → | 音符到达下方对应箭头时按键，长条持续按到末端 |
| 空格 / P | 暂停或继续 |
| R / Esc | 重来或回到选人页 |
| F1 | 从开头逐帧查看演出 |
| F2 | 从 1 分 10 秒预览云层转场和宇宙长镜头 |
| F3 | 观看从落日到星空的完整演出 |
| F4 | 从 1 分 49 秒播放，观看观星室返场 |

在选人页和查看模式均可按 F2、F3 或 F4 跳转。在查看模式中，用空格播放或暂停，左右键逐帧，上下键跳一秒，Home 和 End 前往首尾，Esc 返回。查看模式隐藏下落音符。游戏内对手自动演唱，自己一侧按实际输入计分。每满百连击有提示。上方蓝粉对抗条按双方近期表现计算，长按在尾端结算。提前松开超过 45 毫秒判定为 MISS。

沿用 V8 角色、谱面和原音轨。Aqua 的 EASY / FULL 各有 250 / 562 个音符，Rose 有 275 / 622 个。FULL 含同时按键。原谱由参考视频提取，未额外校订。歌曲结束后有 2 秒待机，接双人击掌和本局成绩。

## 演出时间

| 全曲时间 | 画面 | Blender 帧号 |
| --- | --- | --- |
| 00:00.00 | 观星室的落日，窗外是山顶天文台 | 2D |
| 00:06.92 | 傍晚列车从左向右经过高架桥，山道和天文台亮灯 | 2D |
| 00:22.92 | 星空渐亮，环形行星从屋顶后升起 | 2D |
| 00:42.08 | 蓝粉星轨从塔顶分开，两颗卫星围绕行星运行 | 2D |
| 00:53.00 | 望远镜随着行星升起而抬高 | 2D |
| 01:12.25 | 流星划过，云层下沉，环形行星显现 | 3D 延伸镜头与 2D 云层 |
| 01:14.92 | 飞近环形行星 | 1–480 |
| 01:22.92 | 蓝色卫星掠过镜头 | 481–640 |
| 01:25.58 | 黑洞、星体碎裂与粒子 | 641–1120 |
| 01:33.58 | 穿过视界抵达天文台 | 1121–1760 |
| 01:44.25 | 塔顶的金星穿过云层，落回远处的天文台 | 3D 延伸镜头与 2D 云层 |
| 01:46.92 | 回到同一间观星室，窗外依旧是夜晚 | 2D |
| 01:50.92 | 列车沿同一座高架桥返回 | 2D |
| 02:05.25 | 蓝粉星轨在塔顶重聚 | 2D |
| 02:12.67 | 望远镜归位，小星星谢幕 | 2D |
| 02:20.13 | 歌曲结束，待机 2 秒 | 2D |
| 02:22.13 | 双人击掌 | 尾声 |

## 工程与素材

- **StarDuet/project.godot** 为游戏工程。角色透明 PNG 在 StarDuet/Aqua 和 StarDuet/Rose。frames.json 是每秒 60 帧的角色姿势索引，motion.json 记录前景、待机与频谱，camera.json 记录舞台镜头。notes.json 每项依次为开始秒数、角色、方向、持续秒数。
- **StarDuet/club.dat** 是新增的室内布景，含 3,385 张 1024 × 488 的独立背景帧。窗景每两帧换一张，镜头平移、角色与音符保留各自的节奏。窗景延伸到两段云层转场内。运行 `python starclub.py` 重绘窗景，修改后的转场需要用下方的 Blender 帧和 `python concert.py` 重新合成。
- **StarDuet/flight.dat** 是单独的舞台背景，含 2,080 张 1280 × 488 的独立压缩帧。人物、前景、音符、长按判定和分数由 Godot 单独绘制。encore.dat 为 188 帧片尾动画。自行导出游戏时请把 *.json 和 *.dat 纳入资源。runtime 文件夹用于 Windows 免安装启动。
- **bridge/Stargazer.blend** 是 Blender 4.5.9 LTS 的单摄影机工程，可直接打开。已包含 3D 场景、模型、材质和镜头动画。按时间轴标记定位各段。source/Crossing.blend 仅供造景脚本重建时使用。
- 已附渲染脚本与合成输入。为控制体积，压缩包不重复包含 PNG 渲染缓存或成片 MP4。仅运行游戏和重新合成完整视频都无需重渲 Blender。
- **bridge/handles.py** 根据摄影机首尾位置和运动速度渲染 130 帧入场和 126 帧返场延伸镜头。**sky_change.py** 在角色和判定层后方绘制云层与星迹。若变更 Blender 工程并重渲，先将 bridge/handles 目录里的旧缓存另存到其他目录。

## 重新输出

下列命令在解压目录运行。脚本会更新同名输出，修改前可先复制一份工程。视频合成使用 Windows Arial Bold 字体。制作环境为 Python 3.13、Pillow 13、OpenCV 5、NumPy 2.5 和 imageio-ffmpeg 0.8。

```powershell
python -m pip install -r requirements.txt
python movie.py
python scenery.py
```

scenery.py 输出原速纯背景视频 Observatory-Stage.mp4，保留全曲和最后的两秒待机。movie.py 从游戏背景轨读取画面，输出完整的 Stargazer.mp4 和 39 秒的 Flight-Preview.mp4。若改动 3D 场景，先在 Blender 中保存，再按下列顺序重渲、烘焙并合成。没有 NVIDIA CUDA 设备时将 cuda 换成 cpu。Blender 可执行文件不在 PATH 时请指定本机路径。

```powershell
blender -b bridge/Stargazer.blend --python-exit-code 1 -P bridge/render.py -- cuda 12 100 run 1 1760
blender -b bridge/Stargazer.blend --python-exit-code 1 -P bridge/handles.py -- cuda
python concert.py
python movie.py
python orbit_film.py
```

orbit_film.py 输出不带人物、前景与判定界面的 Cosmos.mp4，使用相应的原音乐片段。验证按键和判定可运行以下命令。

```powershell
.\StarDuet\runtime\Godot_v4.7.2-stable_win64_console.exe --headless --path StarDuet --script res://verify.gd --quit-after 600
```

Godot 及其组件的许可见 StarDuet/runtime/LICENSE-Godot.txt。

## 发布物获取

GitHub 限制单个文件不得超过 100 MiB，以下文件未纳入本仓库，完整成品请从本仓库的 **Releases** 页面下载 `Stargazer-V8-Windows.zip`（约 950 MB，解压即玩）：

| 未入库文件 | 大小 | 获取方式 |
| --- | --- | --- |
| Stargazer-V8-Windows.zip | 950 MB | Releases 附件，解压即玩 |
| StarDuet/club.dat | 428 MB | 包含在上述 zip 内；或运行 `python starclub.py` 重建 |
| StarDuet/flight.dat | 303 MB | 包含在上述 zip 内；或按「重新输出」一节重渲合成 |
| StarDuet/runtime/Godot_v4.7.2-stable_win64.exe | 173 MB | 包含在上述 zip 内；或从 Godot 官网下载 4.7.2 Windows x64 版 |
| Stargazer.mp4 | 137 MB | 运行 `python movie.py` 从游戏背景轨重新合成 |

历史打包快照（check/）与 Blender 渲染缓存（bridge/frames/）为本地工作产物，可由脚本重新生成，同样未入库。仅克隆本仓库时，补齐上述 dat 与运行时后即可用 Play.cmd 启动。
