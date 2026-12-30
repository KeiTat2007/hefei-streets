# 合肥街头

以中国科学技术大学中、东、西三个校区和周边街道为舞台的 3D 游戏，用 Godot 制作，按 1:1 尺寸搭建。

> 个人制作的非官方作品，未获中国科学技术大学授权或认可，不用于商业用途。人物、车标、店名、公交线路和广告都是虚构的。

| 版本 | 内容 | 源码 |
|---|---|---|
| 自由探索版 0.30.1 | 步行、骑车、开车，自由逛校园，1 到 4 人局域网联机 | [合肥街头](合肥街头) |
| 竞速版 0.30.1-r9a | 16 条赛道，和电脑或朋友赛车，1 到 4 人局域网联机 | [合肥街头竞速版_0.30](合肥街头竞速版_0.30) |

## 只想玩游戏

到 [Releases](../../releases/latest) 下载压缩包，不需要安装 Godot 或 Python。

| 文件 | 下载大小 | 解压后 | 启动 |
|---|---|---|---|
| `HeFeiStreets_0.30.1_Windows.zip` | 约 206 MB | 约 432 MB | `HeFei.exe` |
| `HeFeiStreetsRace_0.30.1-r9a_Windows.zip` | 约 268 MB | 约 525 MB | `HeFeiRace.exe` |

**需要的环境**

- 64 位 Windows 10 或 11
- 支持 Vulkan 的显卡，近几年的核显都可以，请先把显卡驱动更新到较新版本
- 竞速版运行时内存占用峰值约 2 GB

**步骤**

1. 把压缩包完整解压，`.exe` 和同名的 `.pck` 必须放在同一个文件夹。
2. 双击 `.exe`。程序没有数字签名，Windows 可能提示“已保护你的电脑”，确认来源后点“更多信息”，再点“仍要运行”。
3. 联机时大家要在同一个局域网，用同一个版本，房主要在防火墙弹窗里点允许。自由探索版用 UDP 29160 和 29161，竞速版用 UDP 29270 到 29275。

按键和玩法见 [自由探索版说明](合肥街头/docs/package/玩法与联机.md) 和 [竞速版说明](合肥街头竞速版_0.30/docs/package/操作说明.md)。

## 从源码运行

**需要的环境**

- [Godot 4.7.2 stable](https://godotengine.org/download/archive/4.7.2-stable/) 标准版（不是 .NET 版）。请用同一个版本，其他版本没有试过。
- 支持 Vulkan 的显卡
- 运行游戏不需要 Python

**步骤**

1. 克隆或下载本仓库。
2. 在 Godot 里点“导入”，选 `合肥街头/game/project.godot` 或 `合肥街头竞速版_0.30/game/project.godot`。
3. 第一次打开会自动导入素材并生成 `.godot` 文件夹，要等一会儿，完成后按 F5 运行。

**导出成 exe**：在 Godot 里装好 4.7.2 的 Windows 导出模板，再用“项目 → 导出”，预设 `Windows Desktop` 已经配好。`tools/export.ps1` 是作者自己用的打包脚本，要求把引擎放在 `合肥街头/tools/engine/godot/`，里面还有出包前的测试核对，一般用不到。

## 相关文件

两个工程的结构相同，各自独立，可以只用其中一个。

| 路径 | 是什么 | 运行时需要吗 |
|---|---|---|
| `game/project.godot`、`main.tscn` | 工程入口 | 需要 |
| `game/src`、`game/shaders` | 代码和着色器 | 需要 |
| `game/assets` | 贴图、人物、车辆、道具、字体、声音 | 需要 |
| `game/data` | 地图、碰撞、树木，竞速版还有赛道和电脑车手数据 | 需要 |
| `game/export_presets.cfg` | 导出设置 | 导出时需要 |
| `tools` | 生成地图、素材、赛道的脚本和测试脚本 | 不需要 |
| `docs/package` | 玩法说明、许可全文，随成品包一起发 | 不需要，转发游戏时请一起带上 |
| `合肥街头/docs/ASSETS.csv` | 每项外部素材的来源、作者、许可和校验值 | 不需要 |
| `合肥街头竞速版_0.30/docs/赛道.md` | 16 条赛道的清单和[总览图](合肥街头竞速版_0.30/docs/赛道总览.png) | 不需要 |

**没有放进仓库的东西**：Godot 引擎、`.godot` 导入缓存、下载来的原始素材 `art_src`、旧版本备份和测试记录。前两样按上面的步骤会有；`art_src` 只在重新生成素材时才需要，按 `ASSETS.csv` 里的地址下载，放到表中写的路径。

## 重新生成地图和素材（可选）

只有想改地图或素材时才需要。

- Python 3.13，作者用的库版本：NumPy 2.5.5、SciPy 1.18.1、Pillow 12.1.0，另外需要 pyclipper 和 requests

```
pip install -r requirements.txt
```

- 重新生成地图：在 `合肥街头/tools/map` 里运行 `python -X utf8 bake.py`，约 10 到 22 分钟，中途需要 1 到 2 GB 磁盘空间。
- 竞速版的赛道脚本在 `合肥街头竞速版_0.30/tools/race`。

## 许可

- 地图数据（`game/data` 里的 `world.json`、`world.bin`、`ring.json`，以及 `tools/map` 里的 `osm_*.json`）由 OpenStreetMap 数据加工而来，© OpenStreetMap 贡献者，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。加工脚本在 `合肥街头/tools/map`。
- 第三方素材按各自的许可使用，包括 MIT、CC0、SIL OFL 和 Copernicus DEM 许可，见 [自由探索版许可与鸣谢](合肥街头/docs/package/许可与鸣谢.md) 和 [竞速版许可与鸣谢](合肥街头竞速版_0.30/docs/package/许可与鸣谢.md)。
- 本项目自制的代码和素材还没有选择开源许可，转载或改编请先联系作者。
- 仓库里没有卫星图、街景照片、商业地图或校园三维模型。
