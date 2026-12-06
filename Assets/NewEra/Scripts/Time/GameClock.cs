using System;

namespace NewEra.Time
{
    /// <summary>
    /// 唯一权威的游戏时钟。所有日期、时刻都从 <see cref="TotalMinutes"/> 派生，
    /// 不单独保存格式化日期——这样存档只存一个整数，永远不会出现两套时间对不上。
    ///
    /// 基础速率：现实 1 秒 = 游戏 12 秒，即 1 游戏分钟需要 5 现实秒。
    /// </summary>
    public sealed class GameClock
    {
        public const double RealSecondsPerGameMinute = 5.0;
        public const double BaseRate = 1.0 / RealSecondsPerGameMinute;

        /// <summary>允许的倍率。与既有实现保持一致。</summary>
        public static readonly double[] AllowedSpeeds = { 0.0, 1.0, 5.0, 20.0, 100.0 };

        public long TotalMinutes { get; private set; }
        public double Speed { get; private set; } = 1.0;
        public double Accumulator { get; private set; }

        /// <summary>每推进一分钟触发一次，参数为推进后的总分钟数。</summary>
        public event Action<long> MinuteAdvanced = delegate { };

        public GameClock(long startMinutes = 0)
        {
            if (startMinutes < 0)
                throw new ArgumentOutOfRangeException(nameof(startMinutes));
            TotalMinutes = startMinutes;
        }

        public bool IsPaused => Speed <= 0.0;

        public CalendarDate Date => JulianCalendar.FromDayNumber(TotalMinutes / 1440);

        public int Hour => (int)((TotalMinutes % 1440) / 60);

        public int Minute => (int)(TotalMinutes % 60);

        /// <summary>分钟在一天中的序号，0 表示 00:00。</summary>
        public int MinuteOfDay => (int)(TotalMinutes % 1440);

        public CalendarDate FlorentineDate => FlorentineStyle.DateFor(Date);

        /// <summary>只接受 AllowedSpeeds 中的值；非法值被忽略并返回 false。</summary>
        public bool SetSpeed(double speed)
        {
            foreach (var allowed in AllowedSpeeds)
            {
                if (Math.Abs(allowed - speed) < 1e-9)
                {
                    Speed = allowed;
                    return true;
                }
            }
            return false;
        }

        /// <summary>
        /// 按现实时间推进。返回本次推进的游戏分钟数。
        /// 非有限值、非正增量、暂停状态都会直接忽略。
        /// </summary>
        public long Advance(double realDeltaSeconds)
        {
            if (double.IsNaN(realDeltaSeconds) || double.IsInfinity(realDeltaSeconds) || realDeltaSeconds <= 0.0)
                return 0;
            if (Speed <= 0.0)
                return 0;

            Accumulator += realDeltaSeconds * BaseRate * Speed;

            long advanced = 0;
            // 不设步数上限：高倍率下超长 delta 会逐分钟补算，保证事件不丢。
            while (Accumulator >= 1.0)
            {
                Accumulator -= 1.0;
                AdvanceOneMinute();
                advanced++;
            }
            return advanced;
        }

        /// <summary>明确跳转若干分钟（旅行、休息等耗时行为使用）。</summary>
        public void AdvanceMinutes(long minutes)
        {
            if (minutes <= 0) return;
            for (long i = 0; i < minutes; i++)
                AdvanceOneMinute();
        }

        private void AdvanceOneMinute()
        {
            TotalMinutes++;
            MinuteAdvanced?.Invoke(TotalMinutes);
        }

        /// <summary>存档快照：只有这两个数是权威状态。</summary>
        public ClockSnapshot Snapshot() => new ClockSnapshot(TotalMinutes, Speed, Accumulator);

        /// <summary>从存档恢复。会校验并拒绝非法值，不改变当前状态。</summary>
        public bool Restore(ClockSnapshot snapshot)
        {
            if (snapshot.TotalMinutes < 0) return false;
            if (double.IsNaN(snapshot.Accumulator) || double.IsInfinity(snapshot.Accumulator)) return false;
            if (snapshot.Accumulator < 0.0 || snapshot.Accumulator >= 1.0) return false;

            bool speedOk = false;
            foreach (var allowed in AllowedSpeeds)
            {
                if (Math.Abs(allowed - snapshot.Speed) < 1e-9) { speedOk = true; break; }
            }
            if (!speedOk) return false;

            TotalMinutes = snapshot.TotalMinutes;
            Speed = snapshot.Speed;
            Accumulator = snapshot.Accumulator;
            return true;
        }
    }

    /// <summary>存档中的时钟状态。</summary>
    public readonly struct ClockSnapshot
    {
        public long TotalMinutes { get; }
        public double Speed { get; }
        public double Accumulator { get; }

        public ClockSnapshot(long totalMinutes, double speed, double accumulator)
        {
            TotalMinutes = totalMinutes;
            Speed = speed;
            Accumulator = accumulator;
        }
    }
}
