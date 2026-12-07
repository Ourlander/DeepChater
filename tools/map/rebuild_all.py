# -*- coding: utf-8 -*-
"""一键重跑三级地图的全部生成步骤，最后跑验收。

默认跳过耗时的 DEM 下载与 Blender 渲染：
  python tools/map/rebuild_all.py
需要一并重建 3D 时：
  python tools/map/rebuild_all.py --with-blender
需要重新下载高程时：
  python tools/map/rebuild_all.py --with-dem
"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BLENDER = os.path.join(ROOT, 'LivingVillage', 'tools', 'local',
                       'blender-4.5.3-windows-x64', 'blender.exe')

STEPS_COMMON = [
    ('地形分层材质', ['tools/map/build_terrain_splat.py']),
    ('建筑贴图与法线', ['tools/map/build_material_textures.py']),
    ('山体阴影', ['tools/map/build_hillshade.py']),
    ('2D 地表合成', ['tools/map/build_terrain_lcc.py']),
    ('托斯卡纳数据与 2D 图稿', ['tools/map/build_toscana_map.py']),
    ('遭遇表', ['tools/map/build_encounters.py']),
    ('地形加权行省', ['tools/map/build_province_terrain.py']),
    ('3D 边界线段', ['tools/map/build_borders.py']),
    ('道路地形路径', ['tools/map/build_road_paths.py']),
    ('兵人模拟', ['tools/map/build_units_sim.py']),
    ('一级数据与图稿', ['tools/map/build_europe_map.py']),
    ('一级政治图', ['tools/map/build_historical_political.py']),
    ('地图地块（欧洲）', ['tools/map/build_territory.py']),
    ('地图地块（托斯卡纳）', ['tools/map/build_territory_toscana.py']),
    ('一级陆地轮廓', ['tools/map/build_vector_land.py']),
    ('一级水系', ['tools/map/build_vector_water.py']),
    ('一级道路', ['tools/map/build_l1_roads.py']),
    ('一级省界', ['tools/map/build_l1_provinces.py']),
    ('托斯卡纳细省格', ['tools/map/build_l1_provinces_fine.py']),
    ('二级省格 LOD2', ['tools/map/build_l1_provinces_lod2.py']),
    ('全欧地形', ['tools/map/build_terrain_europe.py']),
    ('意大利 z9 地形', ['tools/map/build_terrain_region.py', '--dem', 'italy_z9.npy', '--meta', 'italy_z9.json', '--out', 'docs/大地图/art/italy_terrain.png']),
    ('中欧 z9 地形', ['tools/map/build_terrain_region.py', '--dem', 'centraleurope_z9.npy', '--meta', 'centraleurope_z9.json', '--out', 'docs/大地图/art/centraleurope_terrain.png']),
    ('佛兰德斯 z11 高清地形', ['tools/map/build_terrain_rect.py', '--dem', 'flanders_z11.npy', '--meta', 'flanders_z11.json', '--out', 'docs/大地图/art/flanders_terrain.png', '--width', '2400', '--height', '1900', '--json', 'docs/大地图/审查器/l1_regions.js', '--name', 'flanders', '--km', '420']),
    ('拉齐奥 z11 高清地形', ['tools/map/build_terrain_rect.py', '--dem', 'lazio_z11.npy', '--meta', 'lazio_z11.json', '--out', 'docs/大地图/art/lazio_terrain.png', '--width', '2400', '--height', '2000', '--json', 'docs/大地图/审查器/l1_regions.js', '--name', 'lazio', '--km', '420']),
    ('无名小聚落', ['tools/map/build_l1_hamlets.py']),
    ('有名聚落', ['tools/map/build_l1_places.py']),
    ('全欧军队演示', ['tools/map/build_l1_armies.py']),
    ('二级细节', ['tools/map/build_l2_detail.py']),
    ('二级矢量叠加', ['tools/map/build_viewer_l2.py']),
    ('一级城市标签', ['tools/map/build_l1_cities.py']),
    ('纸张颗粒', ['tools/map/build_paper_grain.py']),
    ('河流', ['tools/map/build_rivers.py']),
]

STEPS_VERIFY = [
    ('一键验收', ['tools/map/verify_all.py']),
    ('交付清单', ['tools/map/build_delivery_manifest.py']),
]


def run(name, argv, extra_args=None):
    cmd = [sys.executable] + argv + (extra_args or [])
    t0 = time.time()
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                       encoding='utf-8', errors='ignore')
    dt = time.time() - t0
    ok = p.returncode == 0
    tail = [ln for ln in (p.stdout or '').strip().splitlines() if ln.strip()][-1:] or ['']
    print('  %s %-22s %6.1fs  %s' % ('OK  ' if ok else 'FAIL', name, dt, tail[0][:70]))
    if not ok:
        print('  --- stderr ---')
        print((p.stderr or '')[-1500:])
    return ok


def run_blender():
    import json
    args = [
        '--npy', os.path.join(ROOT, 'docs', '大地图', 'toscana', 'terrain', 'heightmap.npy'),
        '--tex', os.path.join(ROOT, 'docs', '大地图', 'toscana', 'terrain', 'terrain_color.png'),
        '--locations', os.path.join(ROOT, 'docs', '大地图', 'toscana', 'data', 'locations.json'),
        '--roads', os.path.join(ROOT, 'docs', '大地图', 'toscana', 'data', 'roads.json'),
        '--meta', os.path.join(ROOT, 'docs', '大地图', 'toscana', 'terrain', 'heightmap_meta.json'),
        '--borders', os.path.join(ROOT, 'docs', '大地图', 'toscana', 'terrain', 'borders.json'),
        '--out', os.path.join(ROOT, 'docs', '大地图', 'toscana', 'campaign'),
    ]
    cmd = [BLENDER, '--background', '--factory-startup', '--python-exit-code', '1',
           '--python', os.path.join(ROOT, 'tools', 'map', 'build_campaign_scene.py'), '--'] + args
    if not os.path.exists(BLENDER):
        print('  SKIP Blender 未找到：%s' % BLENDER)
        return True
    t0 = time.time()
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                       encoding='utf-8', errors='ignore')
    ok = p.returncode == 0
    print('  %s %-22s %6.1fs' % ('OK  ' if ok else 'FAIL', '三维场景与预制件', time.time() - t0))
    if not ok:
        print((p.stderr or '')[-1500:])
    return ok


def main():
    args = sys.argv[1:]
    print('重跑三级地图（工作目录 %s）' % ROOT)
    t0 = time.time()
    ok = True

    if '--with-dem' in args:
        ok &= run('高程下载', ['tools/map/build_dem.py'])
        ok &= run('宽幅高程', ['tools/map/build_dem_wide.py'])

    for name, argv in STEPS_COMMON:
        if not ok:
            break
        ok &= run(name, argv)

    if ok and '--with-blender' in args:
        ok = run_blender()

    for name, argv in STEPS_VERIFY:
        if not ok:
            break
        ok &= run(name, argv)

    print()
    print('%s 总耗时 %.1fs' % ('全部完成' if ok else '中途失败', time.time() - t0))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
