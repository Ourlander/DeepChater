using System;
using NewEra.Time;

// 无外部依赖的测试运行器。用 dotnet run 执行，退出码非 0 表示失败。
// 之所以不用 xunit：本机 NuGet 访问不稳定，离线可跑优先。

int checks = 0;
int failures = 0;

void Check(bool condition, string label)
{
    checks++;
    if (!condition)
    {
        failures++;
        Console.WriteLine("FAIL  " + label);
    }
}

void CheckEqual<T>(T actual, T expected, string label)
{
    checks++;
    if (!Equals(actual, expected))
    {
        failures++;
        Console.WriteLine($"FAIL  {label}  (期望 {expected}，实际 {actual})");
    }
}

// ---------------------------------------------------------------- 历法

CheckEqual(JulianCalendar.ToDayNumber(1450, 3, 25), 0L, "约定位 1450-03-25 是第 0 天");
CheckEqual(JulianCalendar.FromDayNumber(0), new CalendarDate(1450, 3, 25), "第 0 天反解回约定位");
CheckEqual(JulianCalendar.ToDayNumber(1450, 3, 24), -1L, "年首前一天是第 -1 天");

Check(JulianCalendar.IsLeapYear(1452), "1452 是儒略历闰年");
Check(!JulianCalendar.IsLeapYear(1450), "1450 不是闰年");
CheckEqual(JulianCalendar.DaysInMonth(1452, 2), 29, "闰年二月 29 天");
Check(!JulianCalendar.IsValidDate(1450, 2, 29), "非闰年 2/29 非法");
Check(JulianCalendar.IsValidDate(1452, 2, 29), "闰年 2/29 合法");

// 跨年：12/31 → 1/1
var dec31 = JulianCalendar.ToDayNumber(1450, 12, 31);
CheckEqual(JulianCalendar.FromDayNumber(dec31 + 1), new CalendarDate(1451, 1, 1), "1450-12-31 的次日是 1451-01-01");

// 闰年连续：1452-02-28 → 02-29 → 03-01
var feb28 = JulianCalendar.ToDayNumber(1452, 2, 28);
CheckEqual(JulianCalendar.FromDayNumber(feb28 + 1), new CalendarDate(1452, 2, 29), "1452-02-28 次日是 02-29");
CheckEqual(JulianCalendar.FromDayNumber(feb28 + 2), new CalendarDate(1452, 3, 1), "1452-02-29 次日是 03-01");

// 十年跳：不累积误差（用天数往返校验）
var start = JulianCalendar.ToDayNumber(1450, 3, 25);
var afterTenYears = JulianCalendar.FromDayNumber(start + 3653); // 10 年含 2 个闰日
CheckEqual(JulianCalendar.ToDayNumber(afterTenYears.Year, afterTenYears.Month, afterTenYears.Day), start + 3653,
    "十年跳转后往返一致");

// 大范围往返
var probe = JulianCalendar.ToDayNumber(1400, 1, 1);
var probeEnd = JulianCalendar.ToDayNumber(1500, 12, 31);
bool roundTripOk = true;
for (long d = probe; d <= probeEnd; d += 7)
{
    var cd = JulianCalendar.FromDayNumber(d);
    if (JulianCalendar.ToDayNumber(cd.Year, cd.Month, cd.Day) != d) { roundTripOk = false; break; }
}
Check(roundTripOk, "1400–1500 每 7 天往返一致");

// ---------------------------------------------------------------- 佛罗伦萨纪年

CheckEqual(FlorentineStyle.YearFor(1450, 1, 1), 1449, "1/1 的佛历年比儒略年小 1");
CheckEqual(FlorentineStyle.YearFor(1450, 3, 24), 1449, "3/24 仍是上一年");
CheckEqual(FlorentineStyle.YearFor(1450, 3, 25), 1450, "3/25 年首同岁");
CheckEqual(FlorentineStyle.YearFor(1450, 12, 31), 1450, "12/31 属于当年");
Check(FlorentineStyle.IsNewYear(3, 25), "3/25 是年首");
Check(!FlorentineStyle.IsNewYear(3, 24), "3/24 不是年首");

// 12/31 → 1/1：儒略年 +1，佛历年不变
var newYearEve = JulianCalendar.FromDayNumber(dec31);
var newYearDay = JulianCalendar.FromDayNumber(dec31 + 1);
CheckEqual(FlorentineStyle.YearFor(newYearEve.Year, newYearEve.Month, newYearEve.Day), 1450, "1450-12-31 佛历年 1450");
CheckEqual(FlorentineStyle.YearFor(newYearDay.Year, newYearDay.Month, newYearDay.Day), 1450, "1451-01-01 佛历年仍为 1450");

// ---------------------------------------------------------------- 时钟

var clock = new GameClock();
CheckEqual(clock.TotalMinutes, 0L, "时钟从 0 开始");
CheckEqual(clock.Date, new CalendarDate(1450, 3, 25), "开局日期 1450-03-25");
CheckEqual(clock.Hour, 0, "开局 00:00");

// 暂停
CheckEqual(clock.SetSpeed(0.0), true, "可以暂停");
CheckEqual(clock.Advance(500.0), 0L, "暂停后推进 0 分钟");
CheckEqual(clock.TotalMinutes, 0L, "暂停后总分钟不变");

// 倍率
CheckEqual(clock.SetSpeed(1.0), true, "设为 1 倍");
CheckEqual(clock.Advance(5.0), 1L, "速度 1 下 5 现实秒 = 1 游戏分钟");
CheckEqual(clock.TotalMinutes, 1L, "总分钟 +1");

clock = new GameClock();
clock.SetSpeed(1.0);
CheckEqual(clock.Advance(2.5), 0L, "半分钟不推进");
Check(Math.Abs(clock.Accumulator - 0.5) < 1e-9, "累积量为 0.5");

clock = new GameClock();
clock.SetSpeed(5.0);
CheckEqual(clock.Advance(1.0), 1L, "速度 5 下 1 现实秒 = 1 游戏分钟");

// 非法输入
clock = new GameClock();
clock.SetSpeed(1.0);
CheckEqual(clock.Advance(-1.0), 0L, "负增量被忽略");
CheckEqual(clock.Advance(double.NaN), 0L, "NaN 被忽略");
CheckEqual(clock.Advance(double.PositiveInfinity), 0L, "无穷被忽略");
CheckEqual(clock.SetSpeed(17.0), false, "非法倍率被拒绝");
CheckEqual(clock.Speed, 1.0, "非法倍率不改变当前速度");

// 事件计数
clock = new GameClock();
int events = 0;
clock.MinuteAdvanced += _ => events++;
clock.AdvanceMinutes(60);
CheckEqual(events, 60, "推进 60 分钟触发 60 次事件");
CheckEqual(clock.Hour, 1, "推进 60 分钟后为 01:00");

// 存档往返
clock = new GameClock();
clock.SetSpeed(20.0);
clock.Advance(3.0);
var snap = clock.Snapshot();
var restored = new GameClock();
Check(restored.Restore(snap), "合法快照可以恢复");
CheckEqual(restored.TotalMinutes, clock.TotalMinutes, "恢复后总分钟一致");
CheckEqual(restored.Speed, clock.Speed, "恢复后倍率一致");
Check(Math.Abs(restored.Accumulator - clock.Accumulator) < 1e-9, "恢复后累积量一致");
CheckEqual(restored.Date, clock.Date, "恢复后日期一致");
CheckEqual(restored.FlorentineDate, clock.FlorentineDate, "恢复后佛历日期一致");

// 非法快照
var bad = new ClockSnapshot(10, 1.0, 1.5);
var guard = new GameClock(7);
Check(!guard.Restore(bad), "累积量 ≥1 的快照被拒绝");
CheckEqual(guard.TotalMinutes, 7L, "拒绝后状态不变");
Check(!guard.Restore(new ClockSnapshot(-5, 1.0, 0.0)), "负分钟快照被拒绝");
Check(!guard.Restore(new ClockSnapshot(5, 17.0, 0.0)), "非法倍率快照被拒绝");

// ---------------------------------------------------------------- 格式化

var fmt = new GameClock();
fmt.AdvanceMinutes(10 * 60 + 24);
CheckEqual(DateFormatter.Modern(fmt), "1450年3月25日 10:24", "现代格式");
CheckEqual(DateFormatter.Florentine(fmt), "佛罗伦萨纪年 1450年3月25日", "佛历格式（年首当天同岁）");
CheckEqual(DateFormatter.Display(fmt, false), "1450年3月25日 10:24", "默认不显示佛历");

fmt = new GameClock();
fmt.AdvanceMinutes(1440 * 282); // 从 3/25 推到次年 1/1 附近
Check(fmt.Date.Year == 1451, "跨年后儒略年为 1451");
CheckEqual(fmt.FlorentineDate.Year, 1450, "跨年后佛历年仍为 1450");

Console.WriteLine($"{checks} checks, {failures} failures");
return failures == 0 ? 0 : 1;
