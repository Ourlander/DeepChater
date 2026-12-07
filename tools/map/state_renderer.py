# -*- coding: utf-8 -*-
"""状态地图的增量重绘（原型）。

问题：每改一个县就整张 2400×1600 重画，游戏里不可能每帧这么干。
做法：维护一张缓存画布，改一个地块只重画它的包围盒；边界用全局掩码（毫秒级）保证与全量重画一致。
"""
import io
import json
import os

import numpy as np
from PIL import Image

BORDER = np.array([12, 12, 16], dtype=np.uint8)
ALPHA = 190          # 变化地块覆盖底图的透明度（0–255）
MARGIN_CELLS = 2     # 重绘矩形外扩的格数


class StateRenderer:
    def __init__(self, state_dir, base_png, palette):
        with io.open(os.path.join(state_dir, 'parcels.json'), encoding='utf-8') as f:
            doc = json.load(f)
        self.parcels = doc['parcels']
        self.gh, self.gw = doc['grid']
        self.grid = np.array(Image.open(os.path.join(state_dir, 'parcels.png')).convert('L'),
                             dtype=np.int32)

        base = Image.open(base_png).convert('RGB')
        self.base = np.array(base, dtype=np.uint8)
        self.H, self.W = self.base.shape[:2]
        self.sx = self.W // self.gw
        self.sy = self.H // self.gh

        self.palette = palette
        self.owner = {str(p['id']): p['polity'] for p in self.parcels}
        self.orig = dict(self.owner)
        self.changed = np.zeros((self.gh, self.gw), dtype=bool)
        self.edges = np.zeros((self.gh, self.gw), dtype=bool)
        self.color = np.zeros((self.gh, self.gw, 3), dtype=np.uint8)
        self._rebuild_state()

        self.canvas = self.base.copy()
        self._paint(0, self.H, 0, self.W)

    # ---------- 状态 ----------
    def _rebuild_state(self):
        for p in self.parcels:
            pid = str(p['id'])
            self.color[self.grid == p['id']] = self.palette.get(
                self.owner[pid], (150, 150, 150))
        self.changed[:] = False
        for p in self.parcels:
            pid = str(p['id'])
            if self.owner[pid] != self.orig[pid]:
                self.changed |= (self.grid == p['id'])
        self._rebuild_edges()

    def _rebuild_edges(self):
        e = np.zeros_like(self.changed)
        e[:-1, :] |= self.changed[:-1, :] != self.changed[1:, :]
        e[:, :-1] |= self.changed[:, :-1] != self.changed[:, 1:]
        self.edges = e

    def set_owner(self, parcel_id, polity):
        """改一个地块的归属，返回全分辨率脏矩形 (y0,y1,x0,x1)。"""
        pid = str(parcel_id)
        if self.owner.get(pid) == polity:
            return None
        self.owner[pid] = polity
        mask = self.grid == int(parcel_id)
        ys, xs = np.where(mask)
        if len(ys) == 0:
            return None
        self.color[mask] = self.palette.get(polity, (150, 150, 150))
        self.changed[mask] = (polity != self.orig[pid])
        self._rebuild_edges()

        gy0 = max(0, int(ys.min()) - MARGIN_CELLS)
        gy1 = min(self.gh, int(ys.max()) + 1 + MARGIN_CELLS)
        gx0 = max(0, int(xs.min()) - MARGIN_CELLS)
        gx1 = min(self.gw, int(xs.max()) + 1 + MARGIN_CELLS)
        return (gy0 * self.sy, gy1 * self.sy, gx0 * self.sx, gx1 * self.sx)

    # ---------- 绘制 ----------
    def _paint(self, y0, y1, x0, x1):
        gy0 = max(0, y0 // self.sy - MARGIN_CELLS)
        gy1 = min(self.gh, (y1 + self.sy - 1) // self.sy + MARGIN_CELLS)
        gx0 = max(0, x0 // self.sx - MARGIN_CELLS)
        gx1 = min(self.gw, (x1 + self.sx - 1) // self.sx + MARGIN_CELLS)

        sub_changed = self.changed[gy0:gy1, gx0:gx1]
        sub_color = self.color[gy0:gy1, gx0:gx1]
        sub_edge = self.edges[gy0:gy1, gx0:gx1]

        big_changed = np.repeat(np.repeat(sub_changed, self.sy, axis=0), self.sx, axis=1)
        big_color = np.repeat(np.repeat(sub_color, self.sy, axis=0), self.sx, axis=1)
        big_edge = np.repeat(np.repeat(sub_edge, self.sy, axis=0), self.sx, axis=1)

        y0p, x0p = gy0 * self.sy, gx0 * self.sx
        h, w = big_changed.shape
        region = self.base[y0p:y0p + h, x0p:x0p + w].astype(np.float32)
        a = big_changed.astype(np.float32)[..., None] * (ALPHA / 255.0)
        region = region * (1 - a) + big_color.astype(np.float32) * a
        region[big_edge] = BORDER

        self.canvas[y0p:y0p + h, x0p:x0p + w] = \
            np.clip(region, 0, 255).astype(np.uint8)

    def apply_and_draw(self, parcel_id, polity):
        rect = self.set_owner(parcel_id, polity)
        if rect:
            self._paint(*rect)
        return rect

    def render(self, out_path=None):
        img = Image.fromarray(self.canvas, 'RGB')
        if out_path:
            img.save(out_path)
        return img

    # ---------- 对照：全量重画 ----------
    def full_rebuild(self):
        big_changed = np.repeat(np.repeat(self.changed, self.sy, axis=0), self.sx, axis=1)
        big_color = np.repeat(np.repeat(self.color, self.sy, axis=0), self.sx, axis=1)
        big_edge = np.repeat(np.repeat(self.edges, self.sy, axis=0), self.sx, axis=1)
        big_changed = big_changed[:self.H, :self.W]
        big_color = big_color[:self.H, :self.W]
        big_edge = big_edge[:self.H, :self.W]
        a = big_changed.astype(np.float32)[..., None] * (ALPHA / 255.0)
        out = self.base.astype(np.float32) * (1 - a) + big_color.astype(np.float32) * a
        out[big_edge] = BORDER
        return np.clip(out, 0, 255).astype(np.uint8)
