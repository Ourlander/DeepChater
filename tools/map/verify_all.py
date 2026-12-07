# -*- coding: utf-8 -*-
"""一键验收：跑完所有校验器，生成验收报告。

用法：python tools/map/verify_all.py
产出：docs/大地图/验收报告.md
退出码：全部通过 0，否则 1。
"""
import datetime
import io
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REPORT = os.path.join(ROOT, 'docs', '大地图', '验收报告.md')

CHECKS = [
    ('欧洲数据一致性', ['tools/map/check_map_data.py']),
    ('托斯卡纳数据一致性', ['tools/map/check_map_data.py', 'docs/大地图/toscana/data']),
    ('欧洲与托斯卡纳衔接', ['tools/map/check_links.py']),
    ('欧洲海路穿陆', ['tools/map/check_sea_clipping.py']),
    ('托斯卡纳海路穿陆', ['tools/map/check_sea_clipping.py', 'docs/大地图/toscana/data']),
    ('旅行时间合理性', ['tools/map/check_travel.py']),
    ('托斯卡纳旅行时间', ['tools/map/check_travel.py', 'docs/大地图/toscana/data']),
    ('遭遇表', ['tools/map/check_encounters.py']),
    ('三维产物', ['tools/map/check_campaign.py']),
    ('三套坐标一致性', ['tools/map/check_coords.py']),
    ('2D/3D 行省一致性', ['tools/map/check_province_sync.py']),
    ('FBX 结构', ['tools/map/check_fbx.py']),
    ('分层显示 LOD', ['tools/map/check_lod.py', '--no-render']),
    ('分级切换平滑性', ['tools/map/simulate_zoom.py']),
    ('边界来源与可信度', ['tools/map/check_provenance.py']),
    ('生成确定性', ['tools/map/check_determinism.py']),
    ('兵人模拟', ['tools/map/check_units.py']),
    ('地图状态层（欧洲）', ['tools/map/check_state.py']),
    ('地图状态层（托斯卡纳）', ['tools/map/check_state.py', 'docs/大地图/state/toscana', 'docs/大地图/toscana/data']),
    ('增量重绘一致性', ['tools/map/bench_state_redraw.py']),
    ('运行时寻路', ['tools/map/check_router.py']),
    ('兵人对照用例', ['tools/map/run_unit_cases.py']),
    ('基座贴地', ['tools/map/check_base_contact.py']),
    ('河流数据', ['tools/map/check_rivers.py']),
    ('二级覆盖全欧', ['tools/map/check_l2_coverage.py']),
]


def run(script, args):
    cmd = [sys.executable, script] + args
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                       encoding='utf-8', errors='ignore')
    tail = [ln for ln in (p.stdout or '').strip().splitlines() if ln.strip()][-4:]
    return p.returncode, tail


def dir_size(path):
    total = 0
    count = 0
    for dirpath, _, files in os.walk(path):
        for f in files:
            fp = os.path.join(dirpath, f)
            try:
                total += os.path.getsize(fp)
                count += 1
            except OSError:
                pass
    return count, total / (1024 * 1024)


def main():
    rows = []
    failed = 0
    for name, argv in CHECKS:
        code, tail = run(argv[0], argv[1:])
        ok = code == 0
        if not ok:
            failed += 1
        rows.append((name, ' '.join(argv), ok, ' / '.join(tail[-2:])[:160]))

    count, mb = dir_size(os.path.join(ROOT, 'docs', '大地图'))
    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')

    lines = [
        '# 三级战略地图 · 验收报告',
        '',
        '- 生成时间：%s' % now,
        '- 生成方式：`python tools/map/verify_all.py`（自动跑全部校验器）',
        '- 总体结果：**%s**' % ('全部通过' if failed == 0 else '%d 项失败' % failed),
        '',
        '## 校验结果',
        '',
        '| 检查 | 命令 | 结果 | 摘要 |',
        '| --- | --- | --- | --- |',
    ]
    for name, cmd, ok, summary in rows:
        lines.append('| %s | `%s` | %s | %s |'
                     % (name, cmd, '✅ 通过' if ok else '❌ 失败', summary))
    lines += [
        '',
        '## 资产规模',
        '',
        '- `docs/大地图/` 共 **%d 个文件，%.1f MB**' % (count, mb),
        '- 三级地图：一级欧洲政治图（平面）、二级托斯卡纳（3D 地形 + 行省）、三级局部（3D 聚落）',
        '',
        '## 数据来源与可信度',
        '',
        '- 一级边界：`tools/map/source/historical/world_1400.geojson` 与 `world_1492.geojson`'
        '（aourednik/historical-basemaps，CC-BY-SA）。**两个年份拼接，不是同一年**。',
        '- 每个政体的边界来源见 `docs/大地图/data/polity_sources.json`：史料 27 / 近似 19。',
        '- 托斯卡纳地点坐标为公开地名近似值，非测绘成果。',
        '- 行省边界为地形加权划分，**不是史料边界**。',
        '',
        '## 已知未完成',
        '',
        '1. **Unity 接入验证**：所有数据与模型尚未在引擎内实际导入运行。',
        '2. 一级地图的意大利城邦仍为近似区域（数据集无此政体）。',
        '3. 地形材质为程序化生成，未使用 PBR 扫描素材。',
        '4. 未做运行时分级切换与性能测试。',
        '',
        '## 复现方式',
        '',
        '```powershell',
        '$py = "C:\\Users\\21487\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\python.exe"',
        '& $py tools/map/build_toscana_map.py',
        '& $py tools/map/build_encounters.py',
        '& $py tools/map/build_province_terrain.py',
        '& $py tools/map/build_borders.py',
        '& $py tools/map/build_historical_political.py',
        '& $py tools/map/verify_all.py',
        '```',
        '',
    ]

    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with io.open(REPORT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines))
    print('已生成验收报告：docs/大地图/验收报告.md')
    for name, cmd, ok, summary in rows:
        print('  %s %-14s %s' % ('OK ' if ok else 'FAIL', name, summary))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
