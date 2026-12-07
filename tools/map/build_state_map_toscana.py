# -*- coding: utf-8 -*-
"""渲染托斯卡纳的状态地图（县级地块）。

用法：python tools/map/build_state_map_toscana.py 1454-12-31 docs/大地图/art/state_toscana_1454.png
"""
import importlib.util
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.join(ROOT, 'docs', '大地图', 'toscana')
STATE = os.path.join(ROOT, 'docs', '大地图', 'state', 'toscana')
ART = os.path.join(ROOT, 'docs', '大地图', 'art')
BORDER = (12, 12, 16)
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


def main():
    if len(sys.argv) < 3:
        print('用法：build_state_map_toscana.py <YYYY-MM-DD> <输出路径>')
        return 1
    date, out_path = sys.argv[1], sys.argv[2]

    spec = importlib.util.spec_from_file_location(
        'btm', os.path.join(ROOT, 'tools', 'map', 'build_toscana_map.py'))
    btm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(btm)

    with io.open(os.path.join(STATE, 'parcels.json'), encoding='utf-8') as f:
        pdoc = json.load(f)
    with io.open(os.path.join(STATE, 'history_1450.json'), encoding='utf-8') as f:
        hdoc = json.load(f)
    with io.open(os.path.join(T, 'data', 'polities.json'), encoding='utf-8') as f:
        polities = {p['id']: p for p in json.load(f)}
    with io.open(os.path.join(T, 'data', 'locations.json'), encoding='utf-8') as f:
        locs = {l['id']: l for l in json.load(f)}

    pal = dict(btm.POLITY_COLOR)
    names = {pid: p['name_zh'] for pid, p in polities.items()}
    owner = {p['id']: p['polity'] for p in pdoc['parcels']}
    parcel_of_loc = {p['location']: p['id'] for p in pdoc['parcels']}

    applied = []
    for ev in sorted(hdoc['events'], key=lambda e: e['date']):
        if ev['date'] > date:
            continue
        applied.append(ev['id'])
        if ev['type'] == 'spawn':
            pal[ev['polity']] = tuple(ev.get('color', [150, 40, 40]))
            names[ev['polity']] = ev.get('name', ev['polity'])
        elif ev['type'] == 'transfer':
            for loc in ev['parcels']:
                pid = parcel_of_loc.get(loc)
                if pid is not None:
                    owner[str(pid)] = ev['to']

    png = np.array(Image.open(os.path.join(STATE, 'parcels.png')).convert('L'), dtype=np.int32)
    gh, gw = pdoc['grid']
    SCALE = btm.WIDTH // gw
    base = Image.open(os.path.join(T, 'art', 'toscana_1450_clean.png')).convert('RGB')
    W2, H2 = base.size

    parcels_big = np.array(Image.fromarray(png.astype(np.uint8), 'L')
                           .resize((W2, H2), Image.NEAREST))

    orig = {p['id']: p['polity'] for p in pdoc['parcels']}
    changed = np.zeros_like(parcels_big, dtype=bool)
    for p in pdoc['parcels']:
        o0 = orig[p['id']]
        o1 = owner.get(str(p['id']), o0)
        if o0 != o1:
            changed |= (parcels_big == p['id'])

    # 用变化地块的新颜色覆盖
    color_grid = np.zeros((gh, gw, 3), dtype=np.uint8)
    for p in pdoc['parcels']:
        pol = owner.get(str(p['id']), p['polity'])
        color_grid[png == p['id']] = pal.get(pol, (150, 150, 150))
    color_big = Image.fromarray(color_grid, 'RGB').resize((W2, H2), Image.NEAREST)
    img = Image.composite(color_big, base, Image.fromarray((changed * 190).astype(np.uint8), 'L'))

    # 变化地块轮廓
    cb = np.zeros(changed.shape, dtype=bool)
    cb[:-2, :] |= changed[:-2, :] != changed[2:, :]
    cb[:, :-2] |= changed[:, :-2] != changed[:, 2:]
    edge = Image.fromarray((cb * 255).astype(np.uint8), 'L').filter(ImageFilter.MaxFilter(3))
    img = Image.composite(Image.new('RGB', img.size, BORDER), img, edge)

    # 标签：每个政体在其地块重心
    dr = ImageDraw.Draw(img)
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
    placed = []
    for pid, (slon, slat, n) in sorted(acc.items(), key=lambda kv: -kv[1][2]):
        if n < 2:
            continue
        x, y = btm.to_px(slon / n, slat / n)
        fs = int(max(15, min(30, 11 + 6 * math.log(n + 1))))
        txt = names.get(pid, pid)
        w = len(txt) * fs
        if x - w / 2 < 8 or y < 90 or x + w / 2 > W2 - 8 or y > H2 - 50:
            continue
        box = (x - w / 2, y - fs / 2, x + w / 2, y + fs / 2)
        if any(not (box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3])
               for b in placed):
            continue
        placed.append(box)
        dr.text((box[0] + 1, box[1] + 1), txt, fill=(0, 0, 0), font=font(fs))
        dr.text((box[0], box[1]), txt, fill=INK, font=font(fs, bold=n >= 5))

    # 变化清单
    lines = []
    for p in pdoc['parcels']:
        o0, o1 = orig[p['id']], owner.get(str(p['id']), orig[p['id']])
        if o0 != o1:
            lines.append('%s：%s → %s' % (p['name'],
                                          names.get(o0, o0), names.get(o1, o1)))
    dr.rectangle([0, 0, W2, 74], fill=(10, 12, 16))
    dr.text((24, 14), '托斯卡纳状态地图 · %s' % date, fill=INK, font=font(30))
    dr.text((W2 - 420, 22), '应用事件 %d 条 · 变化地块 %d' % (len(applied), len(lines)),
            fill=(160, 160, 150), font=font(16))
    if lines:
        dr.rectangle([24, 86, 24 + 420, 86 + 26 * min(8, len(lines)) + 16], fill=(10, 12, 16))
        for i, ln in enumerate(lines[:8]):
            dr.text((38, 96 + i * 26), ln, fill=INK, font=font(17))

    os.makedirs(os.path.dirname(os.path.join(ROOT, out_path)), exist_ok=True)
    img.save(os.path.join(ROOT, out_path))
    print('已输出 %s（事件 %d，变化 %d）' % (out_path, len(applied), len(lines)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
