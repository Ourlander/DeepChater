# -*- coding: utf-8 -*-
"""把 MAP-023 RC2 收编进仓库，作为大地图新基线。

保留：运行时需要的全部数据（data/landscape/near/politics/relief/settlements/surface/native_dem/water_art/tools）
      以及被 index.html / viewer.js 引用的 17 张图
剔除：其余验收对比图（100+ 张 jpg）、visual_review_RC1 缓存
旧的 codex-map3d 保留不动，作为历史版本。
"""
import io
import os
import re
import shutil
import sys

SRC = r'F:\dsh-acl-recovery\map023rc2\DeepChater_MAP023_RC2'
DST = r'F:\文艺复兴游戏开发\docs\大地图\审查器\map023'

KEEP_JPG = {
    'Alps_Detail.jpg', 'Coast_IntegrationArt.jpg', 'Europe_Reviewed.jpg',
    'Flanders_Detail.jpg', 'Flanders_Geometry.jpg', 'Garda_WaterArt.jpg',
    'Lakes_StaticLight.jpg', 'Lazio_Geometry.jpg', 'Seam_GeometryArt.jpg',
    'Tuscany_SurfaceArt.jpg', 'Europe_RC2Terrain.jpg', 'Europe_RC2Political.jpg',
    'Europe_RC2Administration.jpg', 'Tuscany_RC2Terrain.jpg',
    'Tuscany_RC2Administration.jpg', 'Florence_RC2Terrain.jpg',
    'Florence_RC2Administration.jpg',
}
KEEP_DIRS = {'data', 'landscape', 'near', 'politics', 'relief', 'settlements',
             'surface', 'native_dem', 'water_art', 'tools'}
SKIP_NAMES = {'visual_review_RC1'}


def main():
    if os.path.isdir(DST):
        shutil.rmtree(DST)
    os.makedirs(DST)
    copied = 0
    total = 0

    for name in sorted(os.listdir(SRC)):
        src = os.path.join(SRC, name)
        if name in SKIP_NAMES:
            continue
        if os.path.isdir(src):
            if name not in KEEP_DIRS:
                continue
            for dirpath, dirnames, filenames in os.walk(src):
                dirnames[:] = [d for d in dirnames if d not in ('__pycache__',)]
                rel = os.path.relpath(dirpath, SRC)
                os.makedirs(os.path.join(DST, rel), exist_ok=True)
                for fn in filenames:
                    s = os.path.join(dirpath, fn)
                    shutil.copy2(s, os.path.join(DST, rel, fn))
                    copied += 1
                    total += os.path.getsize(s)
        else:
            keep = (name.endswith('.md') or name.endswith('.js') or name.endswith('.json')
                    or name.endswith('.html') or name.endswith('.bat') or name.endswith('.sh')
                    or name.endswith('.txt') or name in KEEP_JPG)
            if name.endswith('.jpg') and name not in KEEP_JPG:
                keep = False
            if keep:
                shutil.copy2(src, os.path.join(DST, name))
                copied += 1
                total += os.path.getsize(src)

    print('收编 %d 个文件，%.1f MB → %s' % (copied, total / 1024 / 1024, DST))
    return 0


if __name__ == '__main__':
    sys.exit(main())
