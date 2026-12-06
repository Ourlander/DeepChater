using System;

namespace NewEra.Time
{
    /// <summary>日期显示格式。默认给玩家看现代纪年，佛罗伦萨纪年可选。</summary>
    public static class DateFormatter
    {
        /// <summary>1450年3月25日 10:24</summary>
        public static string Modern(GameClock clock)
        {
            var d = clock.Date;
            return $"{d.Year}年{d.Month}月{d.Day}日 {clock.Hour:00}:{clock.Minute:00}";
        }

        /// <summary>佛罗伦萨纪年 1449年3月25日</summary>
        public static string Florentine(GameClock clock)
        {
            var f = clock.FlorentineDate;
            return $"佛罗伦萨纪年 {f.Year}年{f.Month}月{f.Day}日";
        }

        /// <summary>1450年3月25日 10:24（佛罗伦萨纪年 1450年3月25日）</summary>
        public static string Dual(GameClock clock) => $"{Modern(clock)}（{Florentine(clock)}）";

        /// <summary>按开关输出。默认关闭佛历。</summary>
        public static string Display(GameClock clock, bool showFlorentine)
            => showFlorentine ? Dual(clock) : Modern(clock);
    }
}
