# -*- coding: utf-8 -*-
"""给省界加确定性扰动，去掉 Voronoi 的直尺感。

边界只在"画线"时用，不改变省格填充，所以可以放心扰动。
"""
import json
import math
import random


def jitter_segment(seg, rng, subdivisions=3, amp_scale=0.14, amp_max=0.022):
    """把一段直线折成带随机偏移的折线，端点保持不变。"""
    (x0, y0), (x1, y1) = seg
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return seg
    nx, ny = -dy / L, dx / L          # 法向
    amp = min(amp_max, L * amp_scale)
    pts = [seg[0]]
    for k in range(1, subdivisions):
        t = k / subdivisions
        off = (rng.random() * 2 - 1) * amp
        pts.append([x0 + dx * t + nx * off, y0 + dy * t + ny * off])
    pts.append(seg[1])
    return pts


def smooth_borders(borders, subdivisions=3, amp_scale=0.14, amp_max=0.022):
    """返回 [[x,y], ...] 的折线列表。"""
    out = []
    for seg in borders:
        key = (round(seg[0][0], 3), round(seg[0][1], 3),
               round(seg[1][0], 3), round(seg[1][1], 3))
        rng = random.Random(hash_key(key))
        out.append(jitter_segment(seg, rng, subdivisions, amp_scale, amp_max))
    return out


def hash_key(key):
    h = 0
    for part in key:
        h = (h * 131 + int(round(part * 1000))) & 0xFFFFFFFF
    return h
