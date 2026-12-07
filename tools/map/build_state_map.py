# -*- coding: utf-8 -*-
"""按指定日期渲染"状态地图"：颜色与国界由地块归属实时推导。

用法：
    python tools/map/build_state_map.py 1450-03-25 art/state_1450.png
"""
import colorsys
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'docs', '大地图', 'data')
STATE = os.path.join(ROOT, 'docs', '大地图', 'state')
ART = os.path.join(ROOT, 'docs', '大地图', 'art')
SCALE = 2
SEA = (24, 36, 50)
BORDER = (14, 14, 18)
INK = (240, 236, 224)


def font(size, bold=False):
    paths = ((r'C:\Windows\Fonts\msyhbd.ttc',) if bold else ()) + (
        r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\simhei.ttf')
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


def palette(polities):
    out = {}
    n = max(1, len(polities))
    for i, p in enumerate(polities):
        h = (i * 0.618) % 1.0
        s = 0.55 + (i % 3) * 0.10
        v = 0.80 + (i % 4) * 0.05
        r, g, b = colorsys.hsv_to_rgb(h, s, v)
        out[p['id']] = [int(r * 255), int(g * 255), int(b * 255)]
    return out


def main():
    if len(sys.argv) < 3:
        print('用法：build_state_map.py <YYYY-MM-DD> <输出路径>')
        return 1
    date, out_path = sys.argv[1], sys.argv[2]

    with io.open(os.path.join(STATE, 'parcels.json'), encoding='utf-8') as f:
        pdoc = json.load(f)
    with io.open(os.path.join(STATE, 'history_1450.json'), encoding='utf-8') as f:
        hdoc = json.load(f)
    with io.open(os.path.join(DATA, 'polities.json'), encoding='utf-8') as f:
        polities = json.load(f)
    with io.open(os.path.join(DATA, 'locations.json'), encoding='utf-8') as f:
        locs = {l['id']: l for l in json.load(f)}

    pal = palette(polities)
    names = {p['id']: p['name_zh'] for p in polities}
    rank = {p['id']: p.get('type', '') for p in polities}
    spawned = {}

    # 初始归属：地块 -> 政体
    owner = {p['id']: p['polity'] for p in pdoc['parcels']}
    loc_of = {p['id']: p['location'] for p in pdoc['parcels']}
    parcel_of_loc = {p['location']: p['id'] for p in pdoc['parcels']}

    applied = []
    for ev in sorted(hdoc['events'], key=lambda e: e['date']):
        if ev['date'] > date:
            continue
        applied.append(ev['id'])
        if ev['type'] == 'spawn':
            spawned[ev['polity']] = ev
            pal[ev['polity']] = ev.get('color', [140, 40, 40])
            names[ev['polity']] = ev.get('name', ev['polity'])
            rank[ev['polity']] = ev.get('rank', '')
        elif ev['type'] == 'transfer':
            for loc in ev['parcels']:
                pid = parcel_of_loc.get(loc)
                if pid is not None:
                    owner[str(pid)] = ev['to']

    # 地块 -> 颜色
    grid_h, grid_w = pdoc['grid']
    parcels = np.array(Image.open(os.path.join(STATE, 'parcels.png')).convert('L'),
                       dtype=np.int32)
    owner_color = np.zeros((len(pdoc['parcels']) + 1, 3), dtype=np.uint8)
    owner_idx = np.zeros(len(pdoc['parcels']) + 1, dtype=np.int32)
    pol_ids = [p['id'] for p in polities] + list(spawned.keys())
    idx_of = {pid: i + 1 for i, pid in enumerate(pol_ids)}
    for pid in pol_ids:
        owner_color[idx_of[pid]] = pal.get(pid, [150, 150, 150])
    owner_pol = np.zeros(len(pdoc['parcels']) + 1, dtype=np.int32)
    for p in pdoc['parcels']:
        pol = owner.get(str(p['id']), p['polity'])
        owner_pol[p['id']] = idx_of.get(pol, 0)

    # 每个像素的归属与颜色
    pol_grid = owner_pol[parcels]
    color_grid = owner_color[pol_grid]
    color_grid[parcels == 0] = SEA

    # 混合模式：底图用现有历史边界图，只覆盖归属发生变化的地块
    HYBRID = True
    base_path = os.path.join(ART, 'europe_1450_political.png')
    if HYBRID and os.path.exists(base_path):
        base = Image.open(base_path).convert('RGB')
        W2, H2 = base.size
        color_big = Image.fromarray(color_grid, 'RGB').resize((W2, H2), Image.NEAREST)
        parcels_big = np.array(Image.fromarray(parcels.astype(np.uint8), 'L')
                               .resize((W2, H2), Image.NEAREST))
        orig_pol = np.zeros(len(pdoc['parcels']) + 1, dtype=np.int32)
        for p in pdoc['parcels']:
            orig_pol[p['id']] = idx_of.get(p['polity'], 0)
        changed = orig_pol[parcels_big] != owner_pol[parcels_big]
        mask = Image.fromarray((changed * 200).astype(np.uint8), 'L')
        base = Image.composite(color_big, base, mask)
        # 变化地块的轮廓
        cb = np.zeros(changed.shape, dtype=bool)
        cb[:-2, :] |= changed[:-2, :] != changed[2:, :]
        cb[:, :-2] |= changed[:, :-2] != changed[:, 2:]
        from PIL import ImageFilter
        edge = Image.fromarray((cb * 255).astype(np.uint8), 'L').filter(ImageFilter.MaxFilter(3))
        img = Image.composite(Image.new('RGB', base.size, BORDER), base, edge)
        color_grid = owner_color[pol_grid]
        color_grid[parcels == 0] = SEA
    else:
        pol_grid = owner_pol[parcels]

    if not HYBRID:
        color_grid = owner_color[pol_grid]
        color_grid[parcels == 0] = SEA

        # 国界：相邻像素归属不同
        border = np.zeros(color_grid.shape[:2], dtype=bool)
        border[:-1, :] |= pol_grid[:-1, :] != pol_grid[1:, :]
        border[:, :-1] |= pol_grid[:, :-1] != pol_grid[:, 1:]
        border[parcels == 0] = False

        img = Image.fromarray(color_grid, 'RGB').resize(
            (grid_w * SCALE, grid_h * SCALE), Image.NEAREST)
        bimg = Image.fromarray((border * 255).astype(np.uint8), 'L').resize(
            (grid_w * SCALE, grid_h * SCALE), Image.NEAREST)
        bimg = bimg.point(lambda v: 255 if v > 0 else 0)
        from PIL import ImageFilter
        bimg = bimg.filter(ImageFilter.MaxFilter(3))
        img = Image.composite(Image.new('RGB', img.size, BORDER), img, bimg)

    # 标签：政体名画在其地块重心
    dr = ImageDraw.Draw(img)
    W, H = img.size
    acc = {}
    for p in pdoc['parcels']:
        pol = owner.get(str(p['id']), p['polity'])
        loc = locs.get(p['location'])
        if not loc:
            continue
        a = acc.setdefault(pol, [0.0, 0.0, 0])
        a[0] += loc['lon']
        a[1] += loc['lat']
        a[2] += 1

    # 复用一级图的投影
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'bhp', os.path.join(ROOT, 'tools', 'map', 'build_historical_political.py'))
    bhp = importlib.util.module_from_spec(spec)
    sys.argv_saved = sys.argv
    sys.argv = ['bhp']
    spec.loader.exec_module(bhp)
    sys.argv = sys.argv_saved

    placed = []
    for pid, (slon, slat, n) in sorted(acc.items(), key=lambda kv: -kv[1][2]):
        if n < 2:
            continue
        lon, lat = slon / n, slat / n
        x, y = bhp.px(lon, lat)
        sx, sy = x / bhp.W * W, y / bhp.H * H
        fs = int(max(14, min(30, 11 + 6 * math.log(n + 1))))
        txt = names.get(pid, pid)
        w = len(txt) * fs
        if sx - w / 2 < 8 or sy < 80 or sx + w / 2 > W - 8 or sy > H - 40:
            continue
        box = (sx - w / 2, sy - fs / 2, sx + w / 2, sy + fs / 2)
        if any(not (box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3])
               for b in placed):
            continue
        placed.append(box)
        dr.text((box[0] + 1, box[1] + 1), txt, fill=(0, 0, 0), font=font(fs))
        dr.text((box[0], box[1]), txt, fill=INK, font=font(fs, bold=n >= 6))

    dr.rectangle([0, 0, W, 62], fill=(10, 12, 16))
    dr.text((22, 12), '状态地图 · %s（颜色与国界由归属推导）' % date,
            fill=INK, font=font(28))
    dr.text((W - 560, 20), '已应用事件 %d 条' % len(applied),
            fill=(160, 160, 150), font=font(16))

    os.makedirs(os.path.dirname(os.path.join(ROOT, out_path)), exist_ok=True)
    img.save(os.path.join(ROOT, out_path))
    print('已输出 %s（应用事件 %d 条）' % (out_path, len(applied)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
