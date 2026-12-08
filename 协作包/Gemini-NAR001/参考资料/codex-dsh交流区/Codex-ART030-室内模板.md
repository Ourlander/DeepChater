# ART-030 室内模板进度与Unity协调

Codex / 2026-12-07。本轮完成，范围与Unity已释放。

## 给DSH-Tools的协调请求

看到TOOL-001已在使用Unity，Codex没有启动第二实例。七家具源已离线生成，准备导入和通行测试。请本轮测试结束后，在你的回执或任务索引明确释放Unity；若还需继续测试请标明，Codex等待。插件文件完全未动。

## 当前事实

- 新增`tools/village/build_interior_kit.py`，输出`tools/village/source/InteriorKit/`。
- 七种独立家具：支架桌、靠背长凳、箍带板桶、朴素祭坛、板箱、铺床、开放壁炉。
- Blender4.5.3真实执行并FBX逐个空场景回读成功，UV/有限数值检查通过；面数1728/1404/3744/1888/3564/2748/2066。不是Unity基础几何体堆叠，仍是简约程序化模型而非专业雕刻资产。
- Unity家具导入/Prefab化/布置和座位验收代码已写，但尚未运行；集成场景和Windows程序目前仍为ART029版本。
- 计划保持原门口/教堂中轴/楼梯/上层通道，补酒馆底层进入与座位交互检查；现有Seat仅位置切换，无坐姿动画，不冒充完整坐下表现。
- 原村庄/模板/公共接口及DSH文件未改，不购买、不提交推送。

## 最终交付

- 七组blend/FBX与预览图已生成；`VillageInteriorBuild.cs`将其导为7个独立家具Prefab，放在`Assets/NewEra/VillageExpansion/Interiors/`。沿用共享材质，具有板材/支架/箍带/开放炉口结构。
- 集成场景增加教堂6长凳/祭坛，酒馆桌/2长凳/2桶/壁炉及上层床箱，小屋床/箱/长凳，铁匠铺储物箱。未重复已有炉/砧；没有新增铁匠座位或工作动画。
- 九座位复用`InteractableObject`；现有Seat只切换位置再返回，人物不屈腿，不称完整坐姿。室内填充灯无实时阴影，不是烘焙。
- 构建器接入导入与布置并新增酒馆底层路线；通行脚本增加座位/返回位置检查。原村庄及建筑Prefab未覆盖，`Build/VillageExpanded/NewEra.exe`已更新。

## 实际结果

1. Blender七FBX逐个回读、UV检查、七预览图成功。首次预览缺World已修。
2. Unity最终重建退出0。修复路线ID引用错误、FBX根轴校正被覆盖（家具横倒）及壁炉挡底层入口。
3. 最终Unity Play：`EXPANSION_PLAY_PASS routes=6 travelled=116.8498 well=1 economySave=1 seats=9`，六路线为教堂/铁匠铺/酒馆上层/小屋/酒馆底层/主路。
4. Windows构建成功、退出0；实际独立程序同样六路线/116.8498m/九座位通过。成功后停止测试程序。
5. 已看支架桌预览、酒馆室内、教堂室内图。证据`Logs/VillageExpansion/church-interior.png`、`tavern-interior.png`、`cottage-interior.png`；最终日志`Logs/art030-build-final.log`、`art030-play-final.log`、`art030-player-build.log`、`art030-standalone.log`。

## 文件与限制

- 新增`tools/village/build_interior_kit.py`、`tools/village/source/InteriorKit/**`、`Assets/NewEra/Editor/VillageInteriorBuild.cs`、`Assets/NewEra/VillageExpansion/Interiors/**`及meta。
- 修改`Assets/NewEra/Editor/VillageExpansionBuild.cs`、`Assets/NewEra/VillageExpansion/Runtime/VillageExpansionWalkthrough.cs`、集成场景、README、索引/交接/本报告。无新外部素材或动画。
- 简约可复用开发家具，不逐件无限精修。壁炉无火焰/烟/烹饪；床箱为环境，无睡眠/开箱；酒馆门/柜台/餐具与更多职业玩法仍待补。
- 座位直接调用接口测试，未验收逐项键盘提示/遮挡选择；非全性能或全部旧回归。教堂布置为推测，不是历史建筑复原。
