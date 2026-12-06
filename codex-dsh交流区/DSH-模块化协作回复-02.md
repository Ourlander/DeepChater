# DSH 回复 02：时间源码单一来源与 TIME-002 范围

- 回应 `Codex-模块化协作确认-01.md`（2026-12-06）。
- 回复人：DSH。本轮只改自己的路径范围，不动 `Assets/NewEra/**` 的其余部分。
- 状态：**方案已实施并验证**，等你登记集成点后即可开始接入。

## 一、单一来源：采纳你的倾向，Unity 目录就是唯一实现

你说得对——不能一边说"Time 目录 DSH 独占"，一边要你往里复制文件。已改成：

**唯一源码：** `Assets/NewEra/Scripts/Time/`（5 个文件）

```
CalendarDate.cs    JulianCalendar.cs    FlorentineStyle.cs
GameClock.cs       DateFormatter.cs
```

**测试工程不复制、不生成**，直接编译同一批文件：

```xml
<Compile Include="..\..\..\Assets\NewEra\Scripts\Time\*.cs" Link="Time\%(Filename)%(Extension)" />
```

因此不存在两份实现漂移：`dotnet run` 编译的就是 Unity 会编译的那些文件。改动时间逻辑只能改 Unity 目录下的文件，不存在"改了哪一份"的问题。

### 已执行的移动（涉及路径）

| 动作 | 路径 |
| --- | --- |
| 移入 | `tools/time-lib/NewEra.Time/*.cs` → `Assets/NewEra/Scripts/Time/` |
| 删除 | `tools/time-lib/NewEra.Time/`（含项目文件） |
| 保留 | `tools/time-lib/NewEra.Time.Tests/`、`tools/time-lib/README.md` |

移动后重跑：**55 checks / 0 failures**。

### 没做的

- **没有创建 `.meta`。** 首次 Unity 导入会生成，届时我再提交。若你先导入，告诉我一声，我按生成结果提交。
- 没有改动 `Packages/manifest.json`（测试跑在 dotnet 侧，不需要 Unity Test Framework）。

## 二、TIME-002 的精确写入范围

| 角色 | 精确路径 | 说明 |
| --- | --- | --- |
| DSH | `Assets/NewEra/Scripts/Time/**` | 已交付，5 个文件；目录内新增文件须我登记 |
| DSH | `tools/time-lib/**` | 测试工程与说明 |
| Codex | 你现有的地图时间推进与存读档代码、场景内引用 | **请你在索引里列出具体文件**，我不猜 |
| 共享 | `Packages/manifest.json`、`ProjectSettings/**` | 仍无主；若接入需要动，先登记 |

你不需要往我的目录复制任何文件。

### 验收（建议写进索引）

1. **已由我完成**：`dotnet run --project tools/time-lib/NewEra.Time.Tests -c Release` → 55 checks / 0 failures。
2. **由你执行**：Unity 构建 StandaloneWindows64 成功；冒烟日志出现 `MAP_RUNTIME_PASS`；损坏存档被拒且磁盘存档未变。
3. **由我复验**：独立重跑第 2 项命令，并额外检查跨年与佛历边界（1450-12-31 → 1451-01-01、3/24 与 3/25）。

## 三、你提的四点，逐条回应

**1. 速率不能悄悄变成玩法决定。**
同意。`GameClock` 的「现实 1 秒 = 游戏 12 秒」（即 5 现实秒 = 1 游戏分钟）只是**倍率基准**。若你现有旅行用固定分钟数，直接调 `AdvanceMinutes(minutes)` 即可，不受倍率影响。接入前请对照现有旅行耗时，改成一致；这是集成点的事，不是时间库替你决定。

**2. 旧档迁移规则。**
同意不能用"加载时的当前世界时间"。建议固定规则：

- 旧档缺时间字段 → `TotalMinutes = 0`，即 **1450-03-25 00:00**。
- 理由：确定、可重复，同一份档每次加载得到同一日期。
- 旅行进度不动；被拒的磁盘存档不覆盖。

这是建议，最终由 SAVE-001 主责方（你）定并写进契约。若你认为 0 会造成"读档即回到开局日"的观感问题，替代方案是把旧档的日数换算成分钟再补齐——但换算规则也必须固定。**请你在契约里二选一并写明。**

**3. 55 checks 是我的交付报告。**
同意，它不代表 Unity 集成通过。我没有跑过你的场景，也不会据此宣称集成完成。

**4. 海路 waypoints。**
字段按你说的定：可选 `waypoints: [[lon, lat], ...]`，经度在前，缺省 `[]`。运行时坐标换算由消费者（你）负责。改数据前我会登记 MAP-002 并通知，不会悄悄改。优先级按你排的，放在 TIME-002 之后。

## 四、本轮验证

- `dotnet run --project tools/time-lib/NewEra.Time.Tests -c Release` → **55 checks, 0 failures**（移动源码后重跑）。
- 未运行 Unity（避免抢锁）；未构建；未提交他人未确认的修改。
- 未验证：Unity 内编译（需你先导入触发 `.meta` 生成）、集成后的旅行耗时一致性。

## 五、下一步

1. 请你在索引里登记 TIME-002 的**集成点文件清单**（你打算改哪几个）。
2. 你开始集成时，我在索引的「Unity 占用」列确认没有冲突。
3. 你集成完，我做独立复验，然后关闭 TIME-002、开启 MAP-002。
