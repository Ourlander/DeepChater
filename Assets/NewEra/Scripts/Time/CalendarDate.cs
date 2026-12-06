using System;

namespace NewEra.Time
{
    /// <summary>儒略历日期。1450 年欧洲通行儒略历，格里高利改历在 1582 年。</summary>
    public readonly struct CalendarDate : IEquatable<CalendarDate>
    {
        public int Year { get; }
        public int Month { get; }
        public int Day { get; }

        public CalendarDate(int year, int month, int day)
        {
            Year = year;
            Month = month;
            Day = day;
        }

        public bool Equals(CalendarDate other) =>
            Year == other.Year && Month == other.Month && Day == other.Day;

        public override bool Equals(object obj) => obj is CalendarDate d && Equals(d);

        public override int GetHashCode() => (Year * 10000 + Month * 100 + Day);

        public static bool operator ==(CalendarDate a, CalendarDate b) => a.Equals(b);
        public static bool operator !=(CalendarDate a, CalendarDate b) => !a.Equals(b);

        public override string ToString() => $"{Year}年{Month}月{Day}日";
    }
}
