# -*- coding: utf-8 -*-
"""确定性检查：同一生成器连跑两次，产物哈希必须一致。

这是针对真实踩过的坑——build_historical_political.py 曾因遍历 set
导致两次运行画出不同的 PNG（Python 字符串哈希每次进程随机化）。

用法：python tools/map/check_determinism.py
"""
import hashlib
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CASES = [
    ('一级政治图', ['tools/map/build_historical_political.py'],
     ['docs/大地图/art/europe_1450_political.png',
      'docs/大地图/data/polity_sources.json']),
    ('托斯卡纳数据与图稿', ['tools/map/build_toscana_map.py'],
     ['docs/大地图/toscana/data/locations.json',
      'docs/大地图/toscana/data/roads.json',
      'docs/大地图/toscana/art/toscana_1450.png']),
]

# Blender 一步要跑 20 秒，太慢，不进默认检查；用 --with-blender 单独验
BLENDER_CASE = (
    '三维场景与预制件',
    ['docs/大地图/toscana/campaign/terrain.fbx',
     'docs/大地图/toscana/campaign/settle_capital_v0.fbx',
     'docs/大地图/toscana/campaign/placement.json'],
)


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def run(script):
    p = subprocess.run([sys.executable, script], cwd=ROOT, capture_output=True,
                       text=True, encoding='utf-8', errors='ignore')
    return p.returncode


def main():
    errors = []
    for name, argv, outputs in CASES:
        if run(argv[0]) != 0:
            errors.append('%s 首次运行失败' % name)
            continue
        first = {o: sha(os.path.join(ROOT, o)) for o in outputs
                 if os.path.exists(os.path.join(ROOT, o))}
        if run(argv[0]) != 0:
            errors.append('%s 第二次运行失败' % name)
            continue
        second = {o: sha(os.path.join(ROOT, o)) for o in outputs
                  if os.path.exists(os.path.join(ROOT, o))}
        same = [o for o in first if first.get(o) == second.get(o)]
        diff = [o for o in first if first.get(o) != second.get(o)]
        print('%-20s 一致 %d / 不同 %d' % (name, len(same), len(diff)))
        for o in diff:
            errors.append('%s 两次产出不同：%s' % (name, o))

    print()
    if '--with-blender' in sys.argv:
        import subprocess as sp
        blender = os.path.join(ROOT, 'LivingVillage', 'tools', 'local',
                               'blender-4.5.3-windows-x64', 'blender.exe')
        if not os.path.exists(blender):
            print('SKIP 找不到 Blender')
        else:
            args = [
                '--npy', 'docs/大地图/toscana/terrain/heightmap.npy',
                '--tex', 'docs/大地图/toscana/terrain/terrain_color.png',
                '--locations', 'docs/大地图/toscana/data/locations.json',
                '--roads', 'docs/大地图/toscana/data/roads.json',
                '--meta', 'docs/大地图/toscana/terrain/heightmap_meta.json',
                '--borders', 'docs/大地图/toscana/terrain/borders.json',
                '--out', 'docs/大地图/toscana/campaign',
            ]
            cmd = [blender, '--background', '--factory-startup',
                   '--python-exit-code', '1', '--python',
                   'tools/map/build_campaign_scene.py', '--'] + args
            first = None
            for run_i in range(2):
                sp.run(cmd, cwd=ROOT, capture_output=True)
                cur = {o: sha(os.path.join(ROOT, o)) for o in BLENDER_CASE[1]}
                if run_i == 0:
                    first = cur
                else:
                    diff = [o for o in cur if cur[o] != first.get(o)]
                    print('%-20s 一致 %d / 不同 %d'
                          % (BLENDER_CASE[0], len(cur) - len(diff), len(diff)))
                    for o in diff:
                        errors.append('三维产物两次不同：%s' % o)

    if errors:
        print('错误 %d 条：' % len(errors))
        for e in errors:
            print('  ✗', e)
        print('  提示：检查脚本里是否有 set 遍历、dict 顺序依赖或时间戳写入。')
        return 1
    print('错误 0 条：生成器具备确定性')
    return 0


if __name__ == '__main__':
    sys.exit(main())
