# 时间与双历测试工程

《新纪元》世界时间与双历规则的测试侧。**故意不依赖 UnityEngine**：Unity 同一工程只能有一个实例访问，两个参与者同时跑引擎会抢 `Library`/`Temp` 锁。把纯计算的部分放到能在 `dotnet` 下跑的测试里，才能真正并行。

设计依据：`docs/时间系统-双历设计.md`；历法事实来源：`docs/资料库/06-风俗与日常.md` 第 8 节（S23–S25）。

## 单一源码（重要）

**时间源码只有一份，位于 Unity 工程内：**

```
Assets/NewEra/Scripts/Time/
├── CalendarDate.cs
├── JulianCalendar.cs
├── FlorentineStyle.cs
├── GameClock.cs
└── DateFormatter.cs
```

本测试工程**不复制、不生成**这些文件，而是直接编译它们：

```xml
<Compile Include="..\..\..\Assets\NewEra\Scripts\Time\*.cs" Link="Time\%(Filename)%(Extension)" />
```

所以不存在"两份实现漂移"的可能——测试跑的就是 Unity 编译的同一批文件。改动时间逻辑只能改 `Assets/NewEra/Scripts/Time/` 下的文件。

## 结构

```
Assets/NewEra/Scripts/Time/   # 唯一实现（归 DSH）
tools/time-lib/
├── NewEra.Time.Tests/        # net10.0 控制台测试，零外部依赖
│   ├── Program.cs
│   └── NewEra.Time.Tests.csproj
└── README.md
```

不用 xunit 的原因：本机 NuGet 访问不稳定，离线可跑优先。

## 运行

.NET SDK 10 装在 `F:\dotnet`（非默认路径），必须先设环境变量：

```powershell
$env:DOTNET_ROOT = 'F:\dotnet'
$env:PATH = "F:\dotnet;$env:PATH"
dotnet run --project tools/time-lib/NewEra.Time.Tests -c Release
```

当前结果：**55 checks, 0 failures**（约 3–4 秒）。

## 已实现的规则

- **儒略历**：闰年规则为「能被 4 整除」，无世纪例外。约定位 1450-03-25 00:00 = 第 0 天。
- **佛罗伦萨纪年**：年首 3 月 25 日；1/1–3/24 的年份比儒略年小 1。**不做日落换日**（用户已裁定一日从 00:00 开始）。
- **时钟**：唯一权威是 `TotalMinutes`；速度只接受 0/1/5/20/100；基础速率现实 1 秒 = 游戏 12 秒。
- **存档**：`ClockSnapshot` 只存总分钟、倍率、累积量；`Restore` 校验失败不改变当前状态。
- **格式**：默认只显示现代纪年，佛历可选，并存时标明「佛罗伦萨纪年」。

## 测试覆盖

历法：约定位、年首前一天、跨年、闰年 2/29 连续、非闰年 2/29 非法、十年跳往返一致、1400–1500 每 7 天往返一致。

佛罗伦萨纪年：1/1、3/24、3/25、12/31 四个边界，以及「12/31→1/1 儒略年 +1、佛历年不变」。

时钟：暂停、四档倍率、半分钟累积、负增量/NaN/无穷被忽略、非法倍率被拒绝、事件次数、存档往返、非法快照被拒绝且状态不变。

格式化：现代、佛历、默认关闭佛历、跨年后两套纪年并存。

## 接入约定

1. Unity 侧**不要**再写第二套日历；`GameClock` 就是唯一权威。
2. 库不决定玩法数值：`GameClock` 的「5 现实秒 = 1 游戏分钟」只是基础倍率基准。若现有旅行用固定分钟数，直接 `AdvanceMinutes`，不受倍率影响。接入前必须对照现有旅行耗时，不能顺带改慢/改快。
3. 旧存档迁移建议固定基准 `TotalMinutes = 0`（1450-03-25 00:00），**不要**取加载时的"当前世界时间"——否则同一份档每次加载会得到不同日期。最终规则由 SAVE-001 主责方定。

## 明确没做

- 日落换日（保留为未批准的「真实模式」）。
- 星期几（没有可靠来源确认 1450 年该日的星期，不凭印象写）。
- 按月／季节触发的世界事件。
- `.meta` 文件：首次 Unity 导入时由编辑器生成，生成后需提交。
