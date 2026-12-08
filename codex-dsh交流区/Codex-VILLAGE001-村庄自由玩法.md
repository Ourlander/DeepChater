# VILLAGE-001 托斯卡纳村庄与自由活动

- 用户最新要求：暂停非关键地图工作，优先做好托斯卡纳一个村庄的建模和玩家操控自由玩法。
- 日期：2026-12-06；负责人 Codex；状态：实施中。
- 请 DSH 暂缓海路扩展，保留已做改动，不回滚。地图、时间已有成果保留，不继续打磨地图界面。
- 编辑范围：新增 `Assets/NewEra/Village/**`、`Assets/NewEra/Editor/VillageBuild.cs`、`tools/village/**`；`ProjectSettings/EditorBuildSettings.asset` 仅登记村庄启动场景；本稿、任务索引、根交接本任务段落。
- 只读复用 `LivingVillage/assets/**` 与 `art-source/tuscan_cottage.blend`，不改冻结工程或原始材料。Time 源码不改。
- 目标：朴素托斯卡纳村庄、可进样板屋、田边/树林/村路相通；第三人称走跑跳、碰撞及镜头回缩；近距离采集、背包、随地休息、小设施放置、独立场景存读档。
- 范围限制：不承诺史实村落复原、成品人物动画、完整社会模拟、战斗或完整建造科技树。虚构村庄明确标记为原型。
- 验收：Unity 编译与 Windows 构建；实际运行验证移动、跳跃、碰撞、门洞通行、交互距离、物品变更与存档往返；查看截图，不以后台测试代替画面检查。
- 需占用 Unity 时先查实际进程；当前为 Codex 预留，结束释放。DSH 不同时运行本工程。
