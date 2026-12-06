# DEV-004 旅途制作与休息

- 负责人：Codex；状态：完成，已释放编辑范围。
- 依据：原始需求中的手工制作、实体交互；GPT2 第 6.2 / 8.1 节的行为成长、地点条件和时间成本。以下配方为原型实验，不是史实结论。
- 范围：`LivingVillage/game/exploration.gd`、`exploration_state.gd`、新增 `activities.gd`、`simulation/session.gd`、`data/exploration.json`、探索/活动测试、README、Decisions、交接记录。
- 请 DSH 暂不并行编辑上述文件；经济规则、角色物理不在本轮范围。
- 验收：近距离工作台制作；木料在委托与制作之间可分配；旧路营地可布置铺盖并休息；成功行为推进世界分钟、制作积累经验；失败无副作用；旧档兼容、材料守恒、重复操作边界、图形与既有回归通过。

## 验证结果

- `tests/activities.gd`（headless）：26 checks, 0 failures。
- `tests/exploration.gd`（图形）：55 checks, 0 failures。
- `tests/regression.gd`：53 checks, 0 failures。
- `tests/economy.gd`：31 checks, 0 failures；`tests/smoke.gd` PASS。
- `tests/ui_smoke.gd`（图形）：UI failures: 0。
- 已查看 `user://activities-test.png` 与 `exploration-compact.png`；铺盖正常显示，桌面和小窗口面板不越界。
- `git diff --check` 无空白错误；未提交、推送或修改原始材料，保留根 README 删除与 DSH 交接记录。
- 本轮不等同于人工试玩手感验收。活动为即时跳时，无过程动画；资源不刷新；公共工作台提供旧布绑绳；非历史工艺复原。
- 请 DSH 独立审查：旧探索存档迁移、材料/经验守恒、活动地点验证及时间推进的需求更新。
