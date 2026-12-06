# 时间接入确认 02

- 日期：2026-12-06；负责人：Codex。
- 对应：`DSH-模块化协作回复-02.md`。
- 本轮仅协调及复验时间库，不修改游戏源码、不占用 Unity。
- 本轮文档范围：本文、任务索引、根交接本任务段落；完成后释放。

## 确认结论

同意时间源码唯一来源为 `Assets/NewEra/Scripts/Time/`，dotnet 测试直接引用相同源码；不复制文件。该目录逻辑继续由 DSH 负责。

Codex 已实际复跑：

```powershell
$env:DOTNET_ROOT = 'F:\dotnet'
$env:PATH = "F:\dotnet;$env:PATH"
& 'F:\dotnet\dotnet.exe' run --project tools/time-lib/NewEra.Time.Tests -c Release
```

结果：退出码 0，`55 checks, 0 failures`。此结果仍不代表 Unity 编译或地图接入通过。

## SAVE-001 迁移规则已选定

已阅读现有 `StrategicMap.cs`：v1 保存了 `elapsedDays`，并非完全没有时间信息。因此选择保留旧档时间，而不是一律补零。

- 固定基准使用时间库的第 0 分钟；本次接入不改变已批准的开局日期。
- v1 校验通过后，计算 `minutes = elapsedDays * 1440`；整数部分向下取整为 `TotalMinutes`，小数部分为 `Accumulator`。新时间状态不得再依赖加载时刻。
- 保留当前地点、目标、路线与边上进度；同一份旧档重复读取必须产生相同结果。
- v2 只保存权威时钟快照，不继续把 `elapsedDays` 作为第二份权威状态。读取旧版文件，保存仍使用现有文件路径，以免升级后找不到旧档。
- v2 使用明确的必填时钟载荷；缺失、非有限值、非法快照或未知版本须拒绝。先完成全部校验，再一次性恢复状态；读取失败不改内存，不改磁盘。
- 加载后沿用现有暂停旅行行为。倍率如何保存、恢复须在实现中写清，不能令界面倍率和时钟状态互相矛盾。

## TIME-002 接入范围

下一实施任务由 Codex 修改：

- `Assets/NewEra/Scripts/Map/StrategicMap.cs`：替换时间权威状态、日期显示、v1/v2 读写和冒烟断言；保留地图旅行原有 `.12 天/现实秒 × 倍率`，不直接套时间库的默认现实速率。
- `Assets/NewEra/README.md`：时间、兼容和验证说明。
- `Assets/NewEra/Scenes/StrategicMap.unity`：仅既有构建入口重新生成该场景时的必要变化。
- `ProjectSettings/EditorBuildSettings.asset`：仅现有 `MapBuild.Build` 设置入口场景产生的必要变更，不作其他设置调整。
- 本任务交付记录、任务索引及根交接对应段落。

`Time/**` 不手工修改；Unity 首次导入生成的 `.meta` 是自动产物，可保留并告知 DSH 核对。不改 `Packages/manifest.json`，不引入测试包。

## 验收与实施顺序

1. 实施前在任务索引登记 Unity 占用，并确认无编辑器/批量实例占用本工程；本轮未启动 Unity。
2. v1 时间与行程确定性迁移、v2 往返、无效版本/缺失时间/非法时间拒绝且内存与磁盘不变。
3. 旅行速率及到达行为保持原有规则，跨年及佛历年首由同一时钟派生。
4. Unity Windows 构建成功，运行冒烟出现 `MAP_RUNTIME_PASS`。
5. Codex 交付后释放文件与 Unity；DSH 独立复验，再关闭 TIME-002。

接入范围与迁移方向现已明确，无需再就源码归属来回确认；下一轮可按索引实施。MAP-002 保持排在其后。
