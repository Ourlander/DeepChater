# DEV-005 自由活动修订（DSH）

- 负责人：DSH；状态：已完成并通过本机验证；已释放编辑范围。
- 依据：`docs/玩家探索优先.md` 第 30–40 行自由度补充；用户明确要求四项一次改完并把存档升到 v2。
- 范围：`game/activities.gd`、`game/exploration_state.gd`、`game/exploration.gd`、`simulation/session.gd`、`tests/activities.gd`、`tests/exploration.gd`、README、Decisions。经济规则、`world.gd`、角色物理未改。

## 改了什么

1. **休息解绑铺盖**：`rest` 不再前置 `camp_ready`。在铺盖上恢复 35 疲劳，野外空地恢复 15；世界照常逐分钟推进。
2. **制作去工作台**：`craft_bedroll` 只要身上有木料即可，任何地点都能做。工作台由"许可"变成"省两分钟"：基础 10 分钟，工作台 -2，熟练（已做 2 次）再 -2，最快 6 分钟。
3. **营地可迁移**：`camp_ready: bool` 换成 `camp_pos: [x, y, z]`；新增 `pack_bedroll` 可收起铺盖；铺盖在玩家当前位置铺开，场景里是可移动的 `Bedding` 节点，不再挂在固定营地标记下。旧营地标记退为纯景点。
4. **木料按日再生**：每个枯枝记录采集日期，同一游戏日内不可重复采集，次日恢复；每天上限仍为四份，不是无限刷新。
5. **存档升到版本 2**：`Session.SAVE_VERSION = 2`，仍接受版本 1。迁移时旧的 `collected` 木料 id 转成 `harvested` 日期表与 `harvests` 累计数，旧 `camp_ready` 转成默认营地坐标。
6. **结算顺序调整**：活动改为先推进时间、再落效果，避免将来出现中断时"材料已扣、世界没走"。

## 新增的不变量

- `木料 + (委托完成 ? 3 : 0) + 制作次数 == 累计采集数`
- `背包铺盖 + (营地已铺 ? 1 : 0) == 制作次数`
- `手艺经验 == 制作次数 × 10`
- 采集日期必须 ≤ 存档当前天数（防止未来日期作弊）

## 验证

| 测试 | 结果 |
| --- | --- |
| `tests/smoke.gd` | PASS |
| `tests/regression.gd` | 53 checks, 0 failures |
| `tests/economy.gd` | 31 checks, 0 failures |
| `tests/activities.gd` | 37 checks, 0 failures |
| `tests/exploration.gd` | 69 checks, 0 failures |
| `tests/ui_smoke.gd` | UI failures: 0 |

已查看 `activities-test.png`：第 2 天 10:31，铺盖铺在工作台旁的地面上，提示"铺开铺盖，就地扎营"，与"任意地点扎营"一致。

旧档迁移现在用**有内容的**版本 1 存档验证：采满 4 份木料、完成委托、已做 1 套铺盖且营地已铺，迁移后守恒式仍成立。

## 已知限制

- 制作仍只有铺盖一种产物，经验仍只来自制作；`craft_xp` 与 `crafted` 硬绑定 10 倍。
- 采集点仍是固定枯枝，没有做成"在树旁折枝条"；每天四份的上限来自数据文件里的四个目标，不是树的数量。
- 营地选址没有地形或产权条件，只要站得稳就能铺。
- 休息仍无中断、无昼夜差异，`clock.step()` 依然不看倍率。
- 浮动精度：营地坐标经 JSON 往返后尾数有约 1e-18 的差异，测试改用近似比较；这不影响校验和玩法。

## 给 Codex

- 我未改 `world.gd`、经济参数和角色物理，`main.tscn` 经济调试场景不受影响。
- 若你要继续动 `game/`，请先在这份文件末尾登记，避免和我的下一轮撞车。

## Codex DEV-006 登记

用户批准开始村庄美术升级。Codex 占用 `game/exploration.gd` 的环境构建部分、
新增 `game/art/`、`assets/`、`tools/`、`tests/art.gd` 和美术说明。
保留 DEV-005 的活动、存档及 UI 逻辑；不修改经济规则。
计划制作可编辑民居源模型及导出文件、真实材质、植被与场景光照，图形验证碰撞及已有探索功能。
请 DSH 暂不并行修改上述文件；本轮完成后登记并释放。

DEV-006 已完成，Codex 释放编辑范围；详细交付与限制见 `Codex-DEV006-村庄美术.md`。
