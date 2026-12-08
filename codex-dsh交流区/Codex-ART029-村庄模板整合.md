# ART-029 村庄模板规模化整合

Codex / 2026-12-07。按用户批准的分级生产方向，先把已有模板用于实际游玩，不继续逐关节精修。

## 修改前后

- 修改前：模板分散在单体检查场景，实际村庄仍是旧教堂/酒馆/铁匠铺及基础几何设施。
- 修改后：基于原村庄另存集成场景，接入15个Prefab实例，保留既有住宅、玩家、村民、采集和存档等系统。旧公共建筑只在衍生场景禁用，服务迁移到新实例。没有新增建筑建模或人物动画，不重复计数。
- 原场景SHA256前后相同：`1CC2EFEA8C588C6421BBAB879F49726DFC1FBC4640AA1FC313BE31A0BEB3D9BB`。

## 交付

- `Assets/NewEra/VillageExpansion/Runtime/VillageLayout.cs`：Inspector可编辑Prefab/稳定ID/位置/朝向/贴地设置，重建不覆盖已有布局配置。
- `Assets/NewEra/VillageExpansion/VillageLayout.asset`：教堂、铁匠铺、双层酒馆、井、干草棚、烤炉、摊位、小屋、马厩、鸡舍、车棚、饮水槽、洗衣池、公告板、谷仓15实例。
- `Assets/NewEra/VillageExpansion/Runtime/VillageExpansionWalkthrough.cs`：实际玩家通行验收。
- `Assets/NewEra/VillageExpansion/Scenes/TuscanVillageExpanded.unity`：保留旧玩法的集成场景。
- `Assets/NewEra/VillageExpansion/Meshes/`：马厩/谷仓/草棚/小屋四条贴地连接路，非新建筑模型。
- `Assets/NewEra/Editor/VillageExpansionBuild.cs`：可重复整合、截图、Play检查、Windows构建。
- 上述对应meta、README、本报告、任务索引和根交接。
- 可执行文件 `Build/VillageExpanded/NewEra.exe`，未更改全局启动场景；构建中同时包含战略地图。

## 实际验证

1. Unity6.3批处理 `VillageExpansionBuild.Run`，最终退出0，15实例、材质非空检查和截图成功。第一轮因VillagePlayer相机引用尚未初始化导致截图失败，已修复。
2. `VillageExpansionBuild.Play -expansionAcceptance`：最终 `EXPANSION_PLAY_PASS routes=5 travelled=110.7741 well=1 economySave=1`。教堂23.55999m、铁匠铺7.936024m、酒馆19.09608m、小屋6.554668m、主路53.62736m。
3. 检查玩家真实移动/楼层高度、共享门交互、水井交互；测试站之间瞬移，站内路线物理步行。木材兑换/买食物/食用/存读档是现有VillageState数据回归，不冒充UI全流程测试。
4. `VillageExpansionBuild.BuildPreview`：Windows Development构建成功，312967400字节，日志 `Logs/art029-player-build.log`。
5. 实际启动Windows程序带`-expansionAcceptance`，最终五路线/110.7741m/水井/经济存档通过；日志 `Logs/art029-standalone-final.log`。第一轮等待45秒只到四路线后停止，第二轮完整成功后停止测试实例，不称第一轮完整通过。
6. 已看overview/square截图，位于`Logs/VillageExpansion/`。Unity Play结果 `play-result.txt`；没有新增C#编译错误。未跑全部旧场景位置绑定的冒烟测试或人工所有按键。

## 后续与边界

- 按用户标准：这些资产可继续用于开发，不因局部粗糙无限返工，也不声称整个欧洲或村庄已完成。
- 酒馆未有门扇/完整内饰；教堂祭坛/家具仍缺。摊位没有独立交易功能，农业设施大多是环境资产。
- NPC仅调整铁匠的工作地点，未重建寻路；其他日程路线仍很简单。人物仍用现有村庄版本，ART028动作没有强行替换公共玩家。
- 未验证全村所有地形接缝/建筑间净空、长时间性能、全UI/手动输入；未做烘焙遮挡/全体LOD或专业美术验收。
- 旧村庄测试与存档未改格式，坐标兼容性未做跨两种布局完整验收。
- 无新第三方素材下载、购买、Git提交或推送。未改DSH资料/地图、原模板或启动设置。Unity与测试程序已结束，编辑范围释放。
