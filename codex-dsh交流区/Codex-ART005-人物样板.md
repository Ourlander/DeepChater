# ART-005 人物样板阶段交付

负责人 Codex；2026-12-07。本轮不是 V0.2 最终验收；未提交、推送或购买。

## 资料与改进

- 已阅读 DSH 美术规格表、来源清单、人物/风俗资料和 VILLAGE002 静态审查。
- 采用亚麻内衫、短外衣、长袜、皮鞋、布帽层次；具体裁片与尺寸为推测，不宣称考古复原。S32 课程整理等二手资料及搜索摘要不等于已核验全文。
- 基础人体为此前已核授权的 MPFB 内置 CC0 资产，许可副本见 ART003。衣装、鞋帽和程序化动作在本工程制作，不是商店搬运，也不是全身人体从零雕刻。
- 旧玩家为简化低面数人物/15 骨骼。本轮样板 17 个蒙皮 Mesh、12525 个源顶点、64 骨骼，保留面部、手部连续拓扑，补衣装/鞋底/腰带/帽/眼球/眉部，移除衣下隐藏皮肤面。
- 使用独立 Generic 控制器和 Speed BlendTree，接入 FarmerIdle/Walk/Run；新模型独立朝向配置修正旧 180 度补偿。旧 NPC、旧资产和玩法保留。
- 本轮没有新增建筑、交互或其余职业成品，仅将农民样板接入玩家。

## 文件清单

- 新增 `tools/village/build_farmer_detail.py`。
- 生成 `tools/village/source/FarmerDetail/` 下 blend、前视/面部 PNG、validation.json。
- 生成 `Assets/NewEra/Village/Art/People/FarmerDetail.fbx`、`Prefabs/People/FarmerDetail.prefab`、`Animation/FarmerDetail.controller`、`Materials/FarmerDetail*.mat` 及 meta。
- 修改 `Assets/NewEra/Editor/VillageBuild.cs`、`Assets/NewEra/Village/VillagePlayer.cs`、`VillageSession.cs`。
- 重建 `Assets/NewEra/Village/Scenes/TuscanVillage.unity`、村庄 Windows 产物；构建同时刷新既有生成 Prefab/材质。
- 更新本报告、任务索引和根交接。不修改 DSH 资料、地图或冻结 Godot 工程。

## 实测

1. Blender 4.5.3 后台 `--python-exit-code 1 --python tools/village/build_farmer_detail.py` 退出 0，`FARMER_DETAIL_PASS`，无未绑定 Mesh。
2. Unity 6000.3.29f1 `VillageBuild.Build -villageBuildPlayer` 成功；日志 `Logs/village-art005-build-final.log` 明确 `Build Finished, Result: Success.`。中途工具等待超时，后续确认进程自行完成并退出。
3. `Build/VillagePreview/NewEra.exe` 在 1100×800、800×600 可见窗口各 50 检查通过、退出 0，均有 `VILLAGE_RUNTIME_PASS`。
4. 原 46 项回归保留，涵盖住宅门碰撞/通行、拾取、移动跳跃、交易食物及存档；新增模型、朝向配置、三动画和腿部旋转变化检查。
5. 最终日志 `Logs/village-art005-final.log` / `village-art005-small.log`；同前缀 `-farmer.png` / `-farmer-walk.png`。已查看桌面正面与行走图。早期隐藏窗口为黑图，不作视觉验收。

## 已知问题与未完成

- **没有达到高质量人物美术要求**：衣领/袖口锯齿，帽子贴合不佳，肩部裁片和权重仍需重新修整。
- Unity 仅基础色；Blender 程序布纹未烘焙。缺完整服装 UV/PBR、皮肤细节、成束头发和表情。
- 三动作是程序化运动而非 Mixamo/动捕；跨步僵硬，没有足部 IK/锁定，仍有滑步和穿地风险。骨骼检查通过不等于自然动画验收。
- 未验证 Humanoid；未做 Turn/Interaction/PickUp/Carry/Sit/Work/Talk。本轮女村民、铁匠、守卫未升级。
- 未做全村 LOD、遮挡烘焙、长时性能。关闭阶段仍有 Unity MemoryLeaks 摘要，未定位，不能宣称长期内存稳定。
- 权重检查只排除未绑定顶点，不保证极端姿势无穿模。
- 全村未完成：其余住宅、教堂、酒馆、铁匠铺仍初稿；农业和公共设施待升级。

## 后续与协作

先运行人物脚本再构建 Unity，旧批量人物脚本不生成 FarmerDetail。住宅遵循 ART004 批量后细化顺序。

下一轮先修农民服装/帽子/步态，再派生铁匠围裙和女性服装，不以换色代替职业建模。Unity/玩家进程已结束，本轮占用释放。Git 提交记录：无。
