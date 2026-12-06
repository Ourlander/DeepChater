using System;

namespace NewEra.Time
{
    /// <summary>
    /// 佛罗伦萨纪年（ab Incarnatione）。
    ///
    /// 已核实的事实（docs/资料库/06-风俗与日常.md 第 8 节，来源 S23–S25）：
    /// - 佛罗伦萨一年从 3 月 25 日（天使报喜节）开始，托斯卡纳沿用到 1749 年。
    /// - 3 月 24 日及以前的日期，年份比现代纪年小 1。
    ///
    /// 本实现**只做年首修正**。历史上佛罗伦萨的一日还从日落开始，
    /// 但用户已裁定一日从 00:00 开始，因此不做日落换日。
    /// </summary>
    public static class FlorentineStyle
    {
        public const int NewYearMonth = 3;
        public const int NewYearDay = 25;

        public static bool IsNewYear(int month, int day)
            => month == NewYearMonth && day == NewYearDay;

        /// <summary>给定儒略历日期，返回该日所属的佛罗伦萨纪年年份。</summary>
        public static int YearFor(int julianYear, int month, int day)
        {
            // 3/25 及以后属于当年；1/1–3/24 属于上一年
            bool onOrAfterNewYear = month > NewYearMonth
                                    || (month == NewYearMonth && day >= NewYearDay);
            return onOrAfterNewYear ? julianYear : julianYear - 1;
        }

        /// <summary>把儒略历日期换算成同月同日的佛罗伦萨纪年日期（只有年份不同）。</summary>
        public static CalendarDate DateFor(CalendarDate julian)
            => new CalendarDate(YearFor(julian.Year, julian.Month, julian.Day), julian.Month, julian.Day);
    }
}
