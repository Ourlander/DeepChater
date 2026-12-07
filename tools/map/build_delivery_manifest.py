# -*- coding: utf-8 -*-
"""生成三级地图的交付清单与文件哈希。

产出：
  docs/大地图/交付清单.md        人读：目录用途、复现步骤、文件表
  docs/大地图/delivery_manifest.json  机器读：路径、字节数、sha256

用法：python tools/map/build_delivery_manifest.py
"""
import datetime
import hashlib
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT, 'docs', '大地图')
SCAN = [
    ('docs/大地图/data', '一级（欧洲）数据'),
    ('docs/大地图/art', '一级图稿'),
    ('docs/大地图/toscana/data', '二级三数据'),
    ('docs/大地图/toscana/art', '二级三图稿'),
    ('docs/大地图/toscana/terrain', '高程与地形贴图'),
    ('docs/大地图/toscana/campaign', '三维网格与预制件'),
    ('docs/大地图/审查器', '三级缩放审查器'),
    ('tools/map', '生成器与校验器'),
]
SKIP_EXT = {'.pyc'}


def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def main():
    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    entries = []
    for rel, label in SCAN:
        base = os.path.join(ROOT, rel.replace('/', os.sep))
        if not os.path.isdir(base):
            continue
        for dirpath, _, files in os.walk(base):
            if 'dem_cache' in dirpath.replace('\\', '/'):
                continue
            for name in sorted(files):
                if os.path.splitext(name)[1] in SKIP_EXT:
                    continue
                fp = os.path.join(dirpath, name)
                relpath = os.path.relpath(fp, ROOT).replace(os.sep, '/')
                size = os.path.getsize(fp)
                entries.append(dict(path=relpath, bytes=size, sha256=sha256(fp), group=label))

    total_mb = sum(e['bytes'] for e in entries) / (1024 * 1024)

    manifest = dict(generated=now, file_count=len(entries),
                    total_bytes=sum(e['bytes'] for e in entries), files=entries)
    with io.open(os.path.join(OUT_DIR, 'delivery_manifest.json'), 'w',
                 encoding='utf-8', newline='\n') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)

    groups = {}
    for e in entries:
        groups.setdefault(e['group'], []).append(e)

    lines = [
        '# 三级战略地图 · 交付清单',
        '',
        '- 生成时间：%s' % now,
        '- 文件数：**%d**，合计 **%.1f MB**' % (len(entries), total_mb),
        '- 机器可读清单：`docs/大地图/delivery_manifest.json`（含每个文件的 sha256）',
        '',
        '## 怎么确认拿到的是同一批',
        '',
        '```powershell',
        '# 任取一个文件，与清单里的 sha256 比对',
        'Get-FileHash docs\\大地图\\toscana\\data\\locations.json -Algorithm SHA256',
        '```',
        '',
        '## 目录用途',
        '',
        '| 目录 | 内容 |',
        '| --- | --- |',
    ]
    for rel, label in SCAN:
        lines.append('| `%s` | %s |' % (rel, label))
    lines += ['', '## 文件表', '']
    for label, files in groups.items():
        lines += ['### %s（%d 个，%.1f MB）' % (label, len(files),
                                            sum(f['bytes'] for f in files) / (1024 * 1024)), '',
                  '| 文件 | 大小 | sha256 前 16 位 |', '| --- | --- | --- |']
        for f in sorted(files, key=lambda x: x['path']):
            lines.append('| `%s` | %s | `%s` |'
                         % (f['path'], _human(f['bytes']), f['sha256'][:16]))
        lines.append('')

    lines += [
        '## 从零复现',
        '',
        '```powershell',
        '$py = "C:\\Users\\21487\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\python.exe"',
        '& $py tools/map/build_toscana_map.py          # 二级数据与图稿',
        '& $py tools/map/build_encounters.py           # 遭遇表',
        '& $py tools/map/build_dem.py                  # 高程（首次需下载瓦片）',
        '& $py tools/map/build_terrain_splat.py        # 地形分层材质',
        '& $py tools/map/build_material_textures.py    # 建筑贴图与法线',
        '& $py tools/map/build_province_terrain.py     # 地形加权行省',
        '& $py tools/map/build_borders.py              # 边界线段',
        '# Blender 场景见 docs/大地图/toscana/进度.md 的完整命令',
        '& $py tools/map/build_europe_map.py           # 一级数据与图稿',
        '& $py tools/map/build_historical_political.py # 一级政治图（真实边界）',
        '& $py tools/map/verify_all.py                 # 一键验收',
        '```',
        '',
        '## 尚未包含',
        '',
        '- Unity 工程内的导入与运行验证（`Assets/**` 不在本清单范围）。',
        '- 三级地图的运行时分级切换实现。',
        '- 性能测试数据。',
        '',
    ]

    with io.open(os.path.join(OUT_DIR, '交付清单.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines))

    print('已生成交付清单：%d 个文件，%.1f MB' % (len(entries), total_mb))
    return 0


def _human(n):
    if n >= 1024 * 1024:
        return '%.1f MB' % (n / (1024 * 1024))
    if n >= 1024:
        return '%.0f KB' % (n / 1024)
    return '%d B' % n


if __name__ == '__main__':
    sys.exit(main())
