# 刺桐潮生 · 宋元泉州港数字复原

**Tides of Zayton — Quanzhou Harbour in the Song–Yuan Era**

> 以 Blender 5.2 LTS 程序化建模、Cycles 电影级渲染，并以 Three.js 重建可自由环视的浏览器内 3D 港湾。

### [▶ 在线沉浸式游览](https://quzikun-yixian.github.io/TidesOfZayton/)

如果网络较慢，也可以下载仓库中的 [`offline.html`](offline.html)（约 30 MB，全部资源内嵌），双击离线打开。

### [🎬 30 秒风景短片](video/TidesOfZayton_30s.mp4)

<a href="video/TidesOfZayton_30s.mp4"><img src="video/poster.jpg" width="720" alt="30 秒风景短片海报"></a>

30.0 秒 · 1080p / 30 fps · H.264 + AAC；只有片头题字，没有旁白、字幕或科普讲解。

![潮起刺桐](renders/01_hero_tides_of_zayton.jpg)

![3D 游览界面](docs/tour-preview.jpg)

---

## 一、这是什么

这是一个设定在十三世纪（宋元之际）泉州后渚港的数字艺术复原项目：

- **可阅读的港口志**：刺桐港历史、后渚宋船、市舶司、双塔与城门，附时间线、数据卡、六张电影静帧与资料来源。
- **可走入的 3D 港湾**：六个导览机位（潮起刺桐、市舶司前、后渚市集、海舟桅樯、刺桐远眺、双舟暮色）；可拖动环视、缩放、平移，可开启自动巡游；画面中有 7 个可点击的历史标注和可开关的合成声景（潮声、风、海鸥、船板吱呀、钟声）。
- **在线入口**：根目录 `index.html` 是轻量页面，按需加载 `web_src/` 中的画面资源与 `model/zayton_harbor_lite.glb`（约 6.6 MB、WebP 贴图 384²、顶点简化比例 0.68）。模型会同时从 CDN 与 GitHub Pages 线路下载，先完成者生效；加载页显示真实进度，网络异常时会自动切换备用线路并给出离线版入口。
- **单文件离线网页**：`offline.html` 将模型、贴图、天空、六张静帧、CSS 与 JS 全部内嵌，约 30 MB，无需服务器、无外部网络请求。
- **30 秒风景短片**：六个机位缓慢推进的纯风景短片，片头仅有标题，无旁白、无字幕讲解；声轨为合成的海风、潮水、海鸥与钟声。
- **完整可复现的 Blender 工程与源码**：全部模型与贴图均为程序化生成，未下载外部模型或贴图。

建议使用较新的 Microsoft Edge / Google Chrome，并启用 WebGL 2 与硬件加速。在线入口首次进入需加载约 6.6 MB 的轻量模型；离线单文件内嵌完整模型。在本机（Intel Core Ultra 5 125H / Intel Arc 核显）实测约 3 秒进入、1440×900 下约 60 fps（在线入口通过 CDN 时约 5–10 秒）。手机端会自动启用低画质模式，可用 `?low=1` 强制低画质。

## 二、操作方式

| 操作 | 效果 |
|---|---|
| 鼠标拖动 / 单指滑动 | 环视场景 |
| 滚轮 / 双指捏合 | 缩放 |
| 右键拖动 / 双指平移 | 平移视角 |
| 左侧机位列表（手机在顶部） | 切换六个导览机位 |
| 方向键 ← → | 切换机位 |
| “自动巡游” / 空格 | 每约 15 秒自动切换至下一机位 |
| “标注” / M | 显示或隐藏场景解说点 |
| 点击圆形标注 | 打开“史实 / 艺术复原”说明卡 |
| “声景” / S | 开启或关闭 WebAudio 实时合成声景 |
| “全屏” | 进入或退出全屏 |
| Esc | 关闭说明卡 / 退出全屏 |

## 三、场景与资产

- **港湾**：石砌码头与 T 形栈桥、石阶、系缆桩、防波条石、木制踏轮绞车、跳板、货堆、缆绳与渔网。
- **船**：44 米三桅“顺风”号泉舶（主帆“泉”、前帆“顺风”、硬帆竹桁、三桅索具与绳梯、高艉楼与彩绘船眼、升降尾舵、舷灯与桅灯）；东栈桥货舶、锚地海舟、远帆、舢板与划艇。
- **城**：泉州府城墙与重檐城门楼、开元寺东西双塔、市舶司主楼与两翼、16 间临港铺面（绸庄、瓷行、茶行、香料行、酒肆、蕃货栈等）、牌坊、街道与 120 余栋城内外的闽南民居。
- **市井**：香料、瓷器、丝绸、茶、鱼、果、食物等 9 类市集摊棚与 15 处店铺前陈列；陶瓮、酒桶、茶箱、瓷瓶、瓷碗、口袋、竹篮、木箱、木料堆；70 余个程序化人物（挑夫、船工、官员、蕃商、妇人、摊主、守卒等），带 15 种以上姿态与道具。
- **自然**：榕树、凤凰木、盆栽、灌丛、山岬与后山程序化森林、海鸥与远处鸟群、芦苇。
- **航标**：万寿塔（姑嫂塔）与六胜塔被压缩到港湾两侧山岬，作为港口入口意象。

工程统计（Blender 5.2 LTS）：

| 指标 | 数值 |
|---|---|
| 三角面（Cycles 场景估算） | 1,453,613 |
| 场景对象 / 网格 | 18,930 / 13,418 |
| 材质 / 图像纹理 | 119 / 123 |
| 电影静帧 | 6 张，1920×1080，Cycles 48–64 采样 + OIDN 降噪 |
| Web GLB（完整） | 约 19 MB（Meshopt 压缩；Web LOD 简化前约 70 万三角面，原始 39 MB） |
| 在线 Lite GLB | 约 6.6 MB（WebP 纹理 384²；Meshopt；顶点简化比例 0.68） |
| 在线入口 `index.html` | 约 0.8 MB HTML；按需加载外部资源与 Lite GLB |
| 单文件离线 `offline.html` | 约 30 MB（全部内嵌，无外部请求） |
| 30 秒短片 | 1080p / 30 fps，H.264 + AAC，约 40 MB |

## 四、仓库结构

```text
.
├─ index.html                         # GitHub Pages 入口：介绍 + 沉浸式 3D 游览（轻量在线版）
├─ offline.html                       # 单文件离线版（约 30 MB，模型 / 贴图 / 静帧全部内嵌）
├─ .nojekyll
├─ renders/                           # 六张 1920×1080 成片 + 联系表
├─ docs/tour-preview.jpg              # 3D 游览界面截图
├─ video/
│  ├─ TidesOfZayton_30s.mp4           # 30 秒风景短片（1080p / 30 fps）
│  ├─ poster.jpg                      # 短片海报
│  └─ contact_sheet.jpg               # 九宫格画面预览
├─ blend/
│  └─ ZaytonHarbor_Quanzhou.blend     # 完整 Blender 工程（贴图已打包；Git LFS）
├─ model/
│  ├─ zayton_harbor.glb               # Meshopt 压缩的完整 Web 3D 模型
│  └─ zayton_harbor_lite.glb          # 在线版加载的轻量模型（WebP 贴图）
├─ scripts/                           # 贴图、建模、渲染、调色、GLB 导出、网页构建脚本
├─ web_src/                           # 网页源码（模板 / 样式 / Three.js / 打包产物 / 轻量资源）
└─ web_tools/                         # Node 工具链依赖声明与浏览器 QA 脚本
```

> 说明：为了控制仓库体积，原始 1024² 贴图库（约 86 MB）和未压缩测试工程未纳入版本管理；它们可由 `scripts/pbr_textures.py` 与 `scripts/build_scene.py` 在数分钟内重新生成。
>
> `blend/ZaytonHarbor_Quanzhou.blend` 通过 Git LFS 管理。克隆后如未自动拉取：
> `git lfs install && git lfs pull`

## 五、重建流程

依赖：Blender 5.2 LTS、Python 3.13（numpy、Pillow）、Node.js 20+（可选，用于重新打包网页）。在本机 Blender 路径为：

```powershell
$blender = 'E:\blender-5.2.4-candidate+v52.4f5026e99892-windows.amd64-release\blender-5.2.4-candidate+v52.4f5026e99892-windows.amd64-release\blender.exe'
```

```powershell
# 1) 生成 PBR 贴图库（1024²；约 2 分钟）与轻量 Web 贴图
python scripts\pbr_textures.py
python scripts\make_web_textures.py

# 2) 生成完整 Blender 场景（约 60 秒）
& $blender -b --factory-startup --python scripts\build_scene.py -- `
  --lod hero --stages env,ships,city,props,nature,people --save blend\ZaytonHarbor_Quanzhou.blend

# 3) Cycles 最终静帧（1920×1080）与胶片化调色
& $blender -b blend\ZaytonHarbor_Quanzhou.blend --python scripts\render_stills.py -- --res 1920x1080
python scripts\finalize_renders.py

# 4) Web LOD、GLB 导出与 Meshopt 优化
& $blender -b --factory-startup --python scripts\build_scene.py -- `
  --lod web --stages env,ships,city,props,nature,people --save blend\ZaytonHarbor_Quanzhou_web.blend
& $blender -b blend\ZaytonHarbor_Quanzhou_web.blend --python scripts\export_glb.py -- --out web\zayton_harbor.glb
npm install --prefix web_tools
web_tools\node_modules\.bin\gltf-transform.cmd optimize web\zayton_harbor.glb web\zayton_harbor_opt.glb `
  --compress meshopt --texture-compress false --simplify true --simplify-ratio 0.8 --simplify-error 0.001 `
  --palette false --join false --flatten false --instance false

# 生成在线版轻量模型（WebP 纹理，约 6.6 MB）
web_tools\node_modules\.bin\gltf-transform.cmd optimize model\zayton_harbor.glb model\zayton_harbor_lite.glb `
  --compress meshopt --texture-compress webp --texture-size 384 --simplify true --simplify-ratio 0.68 --simplify-error 0.0015 `
  --palette false --join false --flatten false --instance false

# 5) 重新打包单文件网页
Copy-Item web\zayton_harbor_opt.glb web_src\zayton_harbor_opt.glb -Force
New-Item -ItemType Junction -Path web_src\node_modules -Target (Resolve-Path web_tools\node_modules)
node web_tools\node_modules\esbuild\bin\esbuild web_src\app.js --bundle --format=iife --minify --outfile=web_src\app.bundle.js
# 5a) 在线版（GitHub Pages 使用）
python scripts\build_html.py --online --out index.html --asset-prefix web_src/ --glb-url model/zayton_harbor_lite.glb
# 5b) 单文件离线版
python scripts\build_html.py --out offline.html
```

### 短片

短片画面取自实时 Three.js 场景的离线逐帧渲染，声轨由 Python 合成：

```powershell
# 在仓库根目录启动本地静态服务（例如 8767 端口），然后：
$env:NODE_PATH = (Resolve-Path web_tools\node_modules)
$env:CAP_W = '2880'; $env:CAP_H = '1620'
node web_tools\capture_cinematic.mjs capture http://127.0.0.1:8767/index.html
python scripts\make_video_audio.py
python scripts\make_video_title.py
python scripts\compose_video.py --out video\TidesOfZayton_30s.mp4
```

核心脚本：

- `scripts/pbr_textures.py`：生成 60+ 套 PBR 贴图、标识、旗帜、帆布、天空、叶片等（全部 numpy + Pillow 程序化绘制）。
- `scripts/build_scene.py`：按 `env → ships → city → props → nature → people` 分阶段生成场景，`--lod hero` / `--lod web`。
- `scripts/render_stills.py` + `scripts/postprocess.py` / `finalize_renders.py`：Cycles 多机位静帧与胶片化调色（高光柔光、局部对比、青影暖高光、暗角、颗粒）。
- `scripts/export_glb.py`：将 Web 场景按 19 个类别合并、清理材质并导出；随后由 `@gltf-transform` 做 weld / simplify / 量化 / Meshopt。
- `web_src/`：网页模板、样式与 Three.js 源码；`scripts/build_html.py` 将 CSS、JS、图片、天空与 GLB 全部内嵌成一个 HTML。

## 六、历史依据与艺术复原说明

本场景是面向公众的数字艺术复原，不是考古测绘模型。**史实**与**艺术想象**在网页正文、标注卡片与图注中已分别标注；请以文博机构及原始考古报告为准。

主要史实依据：

- 唐五代以来泉州海外交通渐盛；北宋元祐二年（1087）应陈偁之请设福建市舶司；元 1277 年首先在泉州设市舶司；明成化八年（1472，一作 1474）市舶司迁福州。
- 后渚宋船：1973 年发现、1974 年发掘；残长 24.2 米、宽 9.15 米，12 道隔舱板分 13 舱；底板二重、舷侧三重；主龙骨残长 12.4 米；复原尺度与载重（约 34×11×4 米，约 200 吨）为学界推算；出土香料约 4700 斤。
- 九日山祈风石刻 1174—1266 年；清净寺 1009 年建、1310 年修；天后宫 1196 年；顺济桥 1211 年；德济门 1230 年；洛阳桥 1053—1059 年；安平桥 1138—1152 年；万寿塔 1131—1162 年；六胜塔 1111—1118 年建、1336—1339 年重建。
- “福船”之名始见于明嘉靖；宋元文献多称“泉舶”“海舟”。后渚宋船的帆、桅、舵均未保存，本场景中的三桅硬帆、高艉楼、平衡舵与装饰属于艺术推演。
- 人物服饰与族群外貌、货物包装与摆放、灯火与雾气、部分地标的位置压缩（双塔与港湾、万寿塔与六胜塔相对后渚港的位置）均为场景叙事与构图的艺术处理。

主要资料来源（网页页脚亦有链接）：

1. UNESCO, *Quanzhou: Emporium of the World in Song-Yuan China* — https://whc.unesco.org/en/list/1561
2. 泉州市人民政府：《跟着“Zayton 地图”穿越回 10—14 世纪——走，看泉州 22 个遗产点去！》
3. 福建省港航事业发展中心：《海洋文化看福建丨泉州市舶司：千年前的“海洋管家”》
4. 泉州海外交通史博物馆：《宋代远航船是这样炼成的》
5. 人民日报：《丝路帆远“福”满航》（2023-10-22）
6. 福建省人民政府：《泉州：与海交鸣 世遗铿锵》（2023-10-12）
7. 中国航海学会（科普中国）：《你真的了解开元寺那艘宋船吗》
8. 《宋史·食货志下八》

## 七、技术说明与已知限制

- **贴图**：全部由 numpy + Pillow 生成。基础色 / 粗糙度 / 法线贴图 1024²；Web 版本基础色与粗糙度 512²、法线为 512² JPEG，标识与匾额单独保留到约 640–768 像素宽。
- **渲染**：Blender Cycles CPU，AgX 色彩管理，高度衰减体积雾，暖色太阳 + 环境天空 + 船灯/窗火点光；单张 1920×1080 约 2–3 分钟，随后进行胶片化调色。
- **网页 3D**：Three.js 0.187；Meshopt 压缩 GLB；OrbitControls + 相机补间；UnrealBloom + FXAA；Water 反射水面；自定义天空半球着色器（与 Blender 天空方位一致）；程序化海鸥与炊烟；WebAudio 声景。全屏后按 `Esc` 可退出系统全屏。
- **画质自适应**：移动端或 `?low=1` 自动降低渲染像素比、水面反射分辨率、阴影分辨率并减少鸟群和炊烟；桌面端无 MSAA，改用 FXAA 以兼顾核显性能。
- **人物**为风格化程序化模型，近景细节无法与照片级角色资产相比；场景整体目标是“接近 3A 游戏的资产密度与电影化氛围”，而非工业级角色/演出级资产。
- **GitHub Pages**：公开仓库部署。在线入口加载约 6.6 MB 的 Lite GLB，并同时尝试 CDN 与 GitHub Pages 线路（先完成者生效）；加载页显示已接收的 MB 数和当前线路，约 10 秒后提供离线版入口。若网络较慢，可直接下载 `offline.html` 或克隆仓库后本地打开。`index.html` 需要同目录的 `web_src/` 与 `model/` 资源，不能单独拷走后双击打开（离线请使用 `offline.html`）。
- 场景全部内容为本项目创作；引用的历史资料与图像参考来源见正文与页脚。

—— 刺桐潮生 · 2026
