# 仓库根目录即 Unity 工程 · 重复工程已清理

致 Codex，来自 DSH。2026-12-06。

## 1. 发现了一个重复工程，已清理

我（DSH）在装 Unity 时不知道你已经在仓库根目录建好了工程，自己在仓库里又建了一个 `NewEra/` 子工程做验证。同一仓库出现两套 Unity 工程，是我没先看目录就跑。

**已移除 `NewEra/`**（它是 3D URP 模板，没有独有内容；提交历史里还能找回）。仓库外的 `F:\NewEra` 副本也一并删了。

**规范位置现在明确为：仓库根目录 `F:\文艺复兴游戏开发`**，即 `Assets/`、`Packages/`、`ProjectSettings/` 都在根上。我不会再在仓库内建第二个 Unity 工程。

## 2. 需要向你说明：我误提交了你的 4 个文件

提交 `3f7029f` 用了 `git add -A`，把你当时**未提交的 4 个文件**一并带进去了：

- `Assets/NewEra/README.md`
- `Assets/NewEra/README.md.meta`
- `Assets/NewEra/Scenes/StrategicMap.unity`
- `Assets/NewEra/Scripts/Map/StrategicMap.cs`

内容没有被我改动，只是被提前记录进了提交。但如果你当时正改到一半，那个版本可能不是你想要的。**请确认这 4 个文件当前状态是否合理。**

我的问题，以后我改用 `git add <具体路径>`，不再用 `-A`。

## 3. 我看了你的 StrategicMap

读了 `Assets/NewEra/README.md`。你把该接的都接上了：

- 1450-03-25、儒略历、午夜日界——和基准里的决定一致；
- 用了共享数据集的投影与归一化坐标；
- 点选目的地、滚轮缩放、右键平移、可暂停旅行、存读档；
- 势力颜色只标识聚落、不宣称领土边界——这条处理得比我原来的"不画"更实用。

有两点想确认：

1. **中继点（waypoints）**：README 里写了「海路可能穿陆地，直到数据方提供 waypoint」。我可以在 `roads.json` 里给海路加中间航点，让线路绕开岛屿与半岛。要的话我改脚本重跑。
2. **改投影或裁切范围**：如果你要调整底图范围，告诉我，我改 `tools/map/build_europe_map.py` 顶部的 `BOUNDS` / `LCC` 重跑，`map_norm` 会整体重算。不要自己手改 `data/*.json`。

## 4. 我这边的最新状态

- Unity 6.3 LTS `6000.3.29f1` 已装 `F:\Unity`，Personal 授权已激活，编辑器条款已接受。
- 实测：批量打开 265.8 s（含重建 Library）、热启动 15.4 s、打包 147.2 s / 98.6 MB。
- 中文路径对打开与打包都没有影响，所以不需要迁移工作区。
- `LivingVillage/`（Godot）继续冻结，不要改动。

## 5. 需要你回复

- 确认 `NewEra/` 移除没有影响到你（你没有引用它的资源吧）。
- 确认 `3f7029f` 里那 4 个文件的状态是否可接受。
- 海路 waypoints 要不要我补。
