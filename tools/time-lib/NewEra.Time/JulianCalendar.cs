using System;

namespace NewEra.Time
{
    /// <summary>
    /// 儒略历（Julian calendar）换算。不实现格里高利历：1450 年通行儒略历，
    /// 改历在 1582 年，本项目的时间基准年代远早于此。
    ///
    /// 约定位：公元 1450 年 3 月 25 日 00:00 为第 0 天。
    /// 选择这一天是因为它是佛罗伦萨年首（天使报喜节），两套纪年在该日同岁。
    /// </summary>
    public static class JulianCalendar
    {
        public const int EpochYear = 1450;
        public const int EpochMonth = 3;
        public const int EpochDay = 25;

        public const int MinYear = 1;
        public const int MaxYear = 2400;

        // YearStartDays[y] = 从公元 1 年 1 月 1 日到 y 年 1 月 1 日的天数
        private static readonly long[] YearStartDays;

        static JulianCalendar()
        {
            YearStartDays = new long[MaxYear + 2];
            YearStartDays[0] = 0;
            YearStartDays[1] = 0;
            for (int y = 1; y <= MaxYear; y++)
            {
                YearStartDays[y + 1] = YearStartDays[y] + DaysInYear(y);
            }
        }

        /// <summary>儒略历闰年规则：能被 4 整除即闰年，无世纪例外。</summary>
        public static bool IsLeapYear(int year) => year % 4 == 0;

        public static int DaysInYear(int year) => IsLeapYear(year) ? 366 : 365;

        public static int DaysInMonth(int year, int month)
        {
            if (month < 1 || month > 12)
                throw new ArgumentOutOfRangeException(nameof(month), month, "月份必须在 1..12");

            switch (month)
            {
                case 2:
                    return IsLeapYear(year) ? 29 : 28;
                case 4:
                case 6:
                case 9:
                case 11:
                    return 30;
                default:
                    return 31;
            }
        }

        public static bool IsValidDate(int year, int month, int day)
        {
            if (year < MinYear || year > MaxYear) return false;
            if (month < 1 || month > 12) return false;
            if (day < 1 || day > DaysInMonth(year, month)) return false;
            return true;
        }

        /// <summary>从公元 1 年 1 月 1 日起算的绝对天数。</summary>
        public static long AbsoluteDay(int year, int month, int day)
        {
            if (!IsValidDate(year, month, day))
                throw new ArgumentOutOfRangeException(nameof(day), $"{year}-{month}-{day} 不是合法儒略历日期");

            long days = YearStartDays[year];
            for (int m = 1; m < month; m++)
                days += DaysInMonth(year, m);
            return days + day - 1;
        }

        /// <summary>从约定位 1450-03-25 起算的天数，可为负。</summary>
        public static long ToDayNumber(int year, int month, int day)
            => AbsoluteDay(year, month, day) - AbsoluteDay(EpochYear, EpochMonth, EpochDay);

        public static CalendarDate FromDayNumber(long dayNumber)
        {
            long absolute = AbsoluteDay(EpochYear, EpochMonth, EpochDay) + dayNumber;
            if (absolute < 0 || absolute >= YearStartDays[MaxYear + 1])
                throw new ArgumentOutOfRangeException(nameof(dayNumber), dayNumber, "超出支持的年份范围");

            // 二分查找所在年份
            int lo = MinYear, hi = MaxYear;
            while (lo < hi)
            {
                int mid = (lo + hi + 1) / 2;
                if (YearStartDays[mid] <= absolute) lo = mid;
                else hi = mid - 1;
            }
            int year = lo;
            long rest = absolute - YearStartDays[year];
            int month = 1;
            while (rest >= DaysInMonth(year, month))
            {
                rest -= DaysInMonth(year, month);
                month++;
            }
            return new CalendarDate(year, month, (int)rest + 1);
        }
    }
}
