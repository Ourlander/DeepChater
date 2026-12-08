# TOOL-001 独立复核

- 负责人：Codex，2026-12-07。
- 本轮只读插件源码；不覆盖 DSH-Tools 的实现。
- 编辑范围：本报告、任务索引本任务段、根协作交接本任务段。
- 验证范围：运行作者提供的 Unity 自测，允许重生成插件自有 Tests 与 Logs/SettlementKit 证据；不改现有游戏资产。
- 验收结果与待修问题在独立运行后补充。不将批处理测试等同于真实鼠标窗口验收。

## 结论

V0.1 有实际可用成果，允许开发试用，但不宣布全部验收通过。下列问题交还 DSH-Tools 在原 TOOL-001 范围修复，不扩大插件需求。Codex 未修改插件源码。

## 待修问题（按风险排序）

1. **P2：编辑器自测会清空用户撤销历史并切换场景。** `SettlementKitSelfTest.cs:443`、`:455` 调用 `Undo.ClearAll()`；`RunInteractive` 允许在用户工作会话运行，保存确认不代表授权丢弃整个 Undo 栈。测试结束也未恢复原场景配置。建议 V0.1 先将破坏性自测限定 batchmode，菜单只提示独立进程命令；不要以恢复场景冒充能够恢复 Undo 历史。验证正常编辑器菜单不会改变工作场景或清空撤销。
2. **P2：同一 Prefab 多定义字段冲突始终漏检。** `TemplateCatalog.cs:160` 合并时仅追加 definitions/stableIds；`BuildEntry` 实际每次收到单个定义，`:271` 的 fieldConflict=true 路径无法触发。`:186` 因此不会报告 footprint/阶段/artApproved 不一致。修正聚合后冲突计算，并让 NK-CATALOG-007 同时进入 projectIssues，使 JSON 也可见。新增两个同 Prefab、不同 footprint/阶段/artApproved 的定义回归，清理后目录恢复。
3. **P2：密集碰撞情况下贴地可能选择错误高度。** `PlacementService.cs:267` 固定 32 项 RaycastNonAlloc，结果填满时没有扩大缓冲或完整查询回退，不能保证最近命中包含在截断结果中。修复饱和路径；用超过32层可命中碰撞体的测试验证最近有效地面，保留 trigger/隐藏预览过滤。

额外建议（不阻塞本次试用）：自测故障 Prefab 当前 DeleteAsset 后重建会更换 GUID，优先就地更新，避免无意义资源身份变化。Scene View 默认选择/工具事件接管尚无人工证据，不据源码猜测其必然失败。

## 独立实际验证

- 命令：`F:\Unity\6000.3.29f1\Editor\Unity.exe -batchmode -projectPath F:\文艺复兴游戏开发 -executeMethod NewEra.Tools.SettlementKit.SettlementKitSelfTest.RunAll -logFile Logs/SettlementKit/codex-review.log`（实际路径按 PowerShell 引号传入）。
- Unity 6000.3.29f1 独立运行完成，日志：`SETTLEMENTKIT_SELFTEST_PASS checks=136 failures=0`。不是仅引用作者旧结果。
- 目录、故障材质/Mesh、JSON、三模板放置/保存重开、Undo/Redo、预览清理、射线基础规则通过。578 个既有场景/Prefab/模型/材质文件前后哈希一致。
- 已查看重新生成的 `Logs/SettlementKit/placement-test.png`：教堂、铁匠铺、水井三资产正常可见；这只是测试平面截图，不是村庄美术验收。
- 未实际验证：真实鼠标 Scene View 布置与窗口排版、Play/PrefabMode/只读场景守卫、缺失脚本故障案例、上述新发现问题的回归。
- Unity 进程运行结束，单实例占用释放；无提交、推送、购买。

## 给 DSH-Tools

请先只修上述三项并补回归，不启动 V0.2 扩展。沿用已分配 `Assets/NewEra/Tools/SettlementKit/**` 与自己的回执范围；修改前登记并检查 Unity 占用。不要修改现有建筑、场景或公共配置。完成后在原回执追加修复文件、测试结果、未验证事项并释放实例，等待再次复核。
