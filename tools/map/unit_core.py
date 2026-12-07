# -*- coding: utf-8 -*-
"""兵人移动的核心逻辑（纯 Python，无渲染依赖，便于与 Unity 逐项对照）。

设计要点：**只存「已走里程」，位置由里程在路径上插值得出**。
这样「拆成很多小步」与「一步走完」在数学上必然一致，不会因为浮点累积产生偏差。

接口：
    u = Unit(path=[[lon,lat], ...], speed_km_day=32.0)
    u.advance(hours, speed_fn)
    u.position          # (lon, lat)
    u.remaining_km      # 剩余里程
"""
import math


def km(a, b):
    dy = (b[1] - a[1]) * 111.32
    dx = (b[0] - a[0]) * 111.32 * math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot(dx, dy)


class Unit:
    def __init__(self, path, speed_km_day=32.0, supply=1.0, bounds=None,
                 time_scale=1.0, paused=False):
        if len(path) < 2:
            raise ValueError('路径至少两个点')
        self.path = [(float(p[0]), float(p[1])) for p in path]
        self.seg_km = [km(a, b) for a, b in zip(self.path, self.path[1:])]
        self.total_km = sum(self.seg_km)
        self.speed_km_day = float(speed_km_day)
        self.supply = float(supply)
        self.bounds = bounds                 # (west, south, east, north) 或 None
        self.time_scale = float(time_scale)
        self.paused = bool(paused)
        self.travelled_km = 0.0
        self.elapsed_hours = 0.0
        self.arrived = False

    # ---------- 查询 ----------
    @property
    def remaining_km(self):
        return max(0.0, self.total_km - self.travelled_km)

    @property
    def position(self):
        """按已走里程在路径上插值。"""
        d = min(self.travelled_km, self.total_km)
        acc = 0.0
        for i, seg in enumerate(self.seg_km):
            if d <= acc + seg or i == len(self.seg_km) - 1:
                k = 0.0 if seg <= 1e-12 else (d - acc) / seg
                k = max(0.0, min(1.0, k))
                a, b = self.path[i], self.path[i + 1]
                lon = a[0] + (b[0] - a[0]) * k
                lat = a[1] + (b[1] - a[1]) * k
                return self.__clamp(lon, lat)
            acc += seg
        return self.__clamp(*self.path[-1])

    def __clamp(self, lon, lat):
        if not self.bounds:
            return (lon, lat)
        w, s, e, n = self.bounds
        return (min(max(lon, w), e), min(max(lat, s), n))


    # ---------- 推进 ----------
    def advance(self, hours, speed_fn=None):
        """推进 hours 小时。speed_fn(unit) 可返回当日速度（km/天），默认用自身速度。"""
        if self.paused or hours <= 0 or self.arrived:
            return 0.0
        speed = self.speed_km_day if speed_fn is None else float(speed_fn(self))
        eff_hours = float(hours) * self.time_scale
        self.elapsed_hours += eff_hours
        step = speed / 24.0 * eff_hours
        before = self.travelled_km
        self.travelled_km = min(self.total_km, self.travelled_km + step)
        if self.travelled_km >= self.total_km - 1e-9:
            self.travelled_km = self.total_km
            self.arrived = True
        return self.travelled_km - before
