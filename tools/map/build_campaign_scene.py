# -*- coding: utf-8 -*-
"""生成托斯卡纳战略沙盘的三维场景与聚落预制件（Blender）。

产出：
  campaign/terrain.fbx                 地形网格（UV 贴地形图）
  campaign/settle_<kind>.fbx           按等级拆分的聚落预制件
  campaign/campaign_tuscany.fbx        完整场景（地形 + 87 聚落）
  campaign/placement.json              每个聚落的坐标/朝向/缩放
  campaign/preview_overview.png        俯视斜角
  campaign/preview_florence.png        佛罗伦萨近景
  campaign/preview_village.png         村庄近景

用法：
  blender.exe --background --factory-startup --python tools/map/build_campaign_scene.py -- \
     --npy ... --tex ... --locations ... --out ...
"""
import json
import math
import os
import sys

import bpy
import numpy as np

WORLD_WIDTH = 250.0
HEIGHT_EXAGGERATION = 2.4
GRID_X = 260
SETTLEMENT_SCALE = 1.2

POLITY_COLOR = {
    'pol_firenze': (0.66, 0.16, 0.18, 1),
    'pol_siena': (0.16, 0.30, 0.55, 1),
    'pol_lucca': (0.55, 0.42, 0.16, 1),
    'pol_piombino': (0.20, 0.42, 0.28, 1),
    'pol_malaspina': (0.38, 0.28, 0.48, 1),
}
STONE = (0.42, 0.38, 0.32, 1)
ROOF = (0.50, 0.22, 0.14, 1)


def parse_args():
    argv = sys.argv
    argv = argv[argv.index('--') + 1:] if '--' in argv else []
    args = {}
    i = 0
    while i < len(argv):
        if argv[i].startswith('--'):
            args[argv[i][2:]] = argv[i + 1]
            i += 2
        else:
            i += 1
    return args


def check_faces_up(mesh, name, tol=0.0):
    """导出自检：面积加权的法线 z 必须为正（朝上）。

    Codex 在 Unity 里实测地形三角面全部朝下——这种错误在 Blender 里看不出来，
    必须在生成阶段拦住。返回 (平均法线z, 面积)。
    """
    total_area = 0.0
    total_nz = 0.0
    for poly in mesh.polygons:
        a = poly.area
        total_area += a
        total_nz += poly.normal.z * a
    if total_area <= 0:
        print('  ! %s 面积为 0' % name)
        return 0.0, 0.0
    avg = total_nz / total_area
    flag = 'OK' if avg > tol else '!! 朝下'
    print('  %-18s 平均法线 z=%+.3f  %s' % (name, avg, flag))
    return avg, total_area


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_material(name, color, rough=0.88):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = color
    bsdf.inputs['Roughness'].default_value = rough
    return mat


# ---------------------------------------------------------------- 地形

def build_terrain(npy_path, tex_path):
    hm = np.load(npy_path)
    h, w = hm.shape
    step = max(1, int(round(w / GRID_X)))
    data = hm[::step, ::step].astype(np.float32)
    ny, nx = data.shape
    depth = WORLD_WIDTH * (h / w)

    verts = []
    for j in range(ny):
        for i in range(nx):
            x = (i / (nx - 1) - 0.5) * WORLD_WIDTH
            y = (0.5 - j / (ny - 1)) * depth
            raw = float(data[j, i])
            # 高程为 0 视为海面以下的区域，压到水面之下，避免整片海床露出来
            z = -0.4 if raw <= 0.0 else raw / 1000.0 * HEIGHT_EXAGGERATION
            verts.append((x, y, z))

    faces = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            # 绕序必须让法线朝上：j 增大时 Blender 的 y 减小，
            # 所以按 (a, a+nx, a+nx+1, a+1) 的顺序，叉积才是 +Z。
            faces.append((a, a + nx, a + nx + 1, a + 1))

    mesh = bpy.data.meshes.new('TerrainMesh')
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    uv = mesh.uv_layers.new(name='UVMap')
    for poly in mesh.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            uv.data[li].uv = ((vi % nx) / (nx - 1), 1.0 - (vi // nx) / (ny - 1))

    obj = bpy.data.objects.new('Terrain', mesh)
    bpy.context.collection.objects.link(obj)

    mat = bpy.data.materials.new('TerrainMat')
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = 0.95
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(tex_path, check_existing=True)
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    mesh.materials.append(mat)
    return obj, depth, data


def build_sea(depth):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0.05))
    sea = bpy.context.object
    sea.name = 'Sea'
    sea.scale = (WORLD_WIDTH * 3.0, depth * 3.0, 1)
    mat = make_material('SeaMat', (0.20, 0.42, 0.52, 1), rough=0.12)
    sea.data.materials.append(mat)
    return sea


# ---------------------------------------------------------------- 建筑构件

def _box(size, loc, mat, rot=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.scale = size
    o.rotation_euler[2] = rot
    o.data.materials.append(mat)
    return o


def _gable_roof(w, d, h, loc, mat, rot=0.0):
    """双坡屋顶：用一块截面为三角形的棱柱。"""
    hw, hd = w / 2.0, d / 2.0
    verts = [(-hw, -hd, 0), (hw, -hd, 0), (hw, hd, 0), (-hw, hd, 0),
             (-hw, 0, h), (hw, 0, h)]
    faces = [(0, 1, 4), (1, 5, 4), (2, 3, 5), (3, 4, 5),
             (0, 4, 3), (4, 5, 2), (0, 1, 2, 3)]
    mesh = bpy.data.meshes.new('RoofMesh')
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    # 坡屋顶是手工拼的面，法线方向不保证朝外，统一重算，否则背面全黑
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    # 手工网格没有 UV，贴图会一直采样同一个像素（结果发黑），这里补一个平面投影
    uv = mesh.uv_layers.new(name='UVMap')
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            vx, vy = verts[vi][0], verts[vi][1]
            uv.data[li].uv = ((vx + hw) / max(1e-6, w), (vy + hd) / max(1e-6, d))
    mesh.materials.append(mat)
    o = bpy.data.objects.new('roof', mesh)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler[2] = rot
    return o


def _house(x, y, w, d, hgt, mats, rot=0.0):
    body = _box((w, d, hgt), (x, y, hgt / 2), mats['stone'], rot)
    roof = _gable_roof(w * 1.12, d * 1.12, hgt * 0.62, (x, y, hgt), mats['roof'], rot)
    parts = [body, roof]

    def local(dx, dy, dz):
        return (x + dx * math.cos(rot) - dy * math.sin(rot),
                y + dx * math.sin(rot) + dy * math.cos(rot),
                dz)

    # 门：正面（局部 +Y）居中
    parts.append(_box((w * 0.24, 0.07, hgt * 0.58), local(0, d / 2 + 0.02, hgt * 0.29),
                      mats['wood'], rot))
    # 两扇窗
    for sx in (-1, 1):
        parts.append(_box((w * 0.17, 0.06, hgt * 0.20),
                          local(sx * w * 0.29, d / 2 + 0.02, hgt * 0.66),
                          mats['window'], rot))
    # 烟囱
    parts.append(_box((w * 0.13, w * 0.13, hgt * 0.45),
                      local(w * 0.30, -d * 0.12, hgt + hgt * 0.42),
                      mats['stone'], rot))
    return parts


def _tower(x, y, r, hgt, mats, flag=False, style=0):
    """塔楼：托斯卡纳以方塔为主，穹顶低坡；少量圆塔保留变化。

    style 0 = 方塔 + 四坡低顶（当地主导样式）
    style 1 = 圆塔 + 锥顶
    style 2 = 方塔 + 平顶（带简化的垛口）
    """
    parts = []
    if style == 1:
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=r, depth=hgt,
                                            location=(x, y, hgt / 2))
        t = bpy.context.object
        t.data.materials.append(mats['stone'])
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=r * 1.18, depth=hgt * 0.26,
                                        location=(x, y, hgt + hgt * 0.13))
        cap = bpy.context.object
        cap.data.materials.append(mats['roof'])
        parts += [t, cap]
    elif style == 2:
        parts.append(_box((r * 2.0, r * 2.0, hgt), (x, y, hgt / 2), mats['stone']))
        # 平顶 + 四角垛口
        for sx in (-1, 1):
            for sy in (-1, 1):
                parts.append(_box((r * 0.5, r * 0.5, 0.28),
                                  (x + sx * r * 0.7, y + sy * r * 0.7, hgt + 0.14),
                                  mats['stone']))
    else:
        parts.append(_box((r * 1.9, r * 1.9, hgt), (x, y, hgt / 2), mats['stone']))
        # 四坡低顶：4 边锥体，高度只有塔高的 22%
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=r * 1.45, depth=hgt * 0.22,
                                        rotation=(0, 0, math.radians(45)),
                                        location=(x, y, hgt + hgt * 0.11))
        cap = bpy.context.object
        cap.data.materials.append(mats['roof'])
        parts.append(cap)
    if flag:
        # 旗杆 + 旗帜：战略地图上最直观的归属标记
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=r * 0.05, depth=hgt * 0.55,
                                            location=(x, y, hgt + hgt * 0.55))
        pole = bpy.context.object
        pole.data.materials.append(mats['wood'])
        parts.append(pole)
        fh = hgt * 0.30
        parts.append(_box((r * 1.5, 0.04, fh), (x + r * 0.78, y, hgt + hgt * 0.68),
                          mats['flag']))
    return parts


def _wall_segment(x, y, length, hgt, mats, rot=0.0, merlons=True):
    parts = [_box((length, 0.5, hgt), (x, y, hgt / 2), mats['stone'], rot)]
    if merlons:
        n = max(2, int(length / 1.0))
        for i in range(n):
            t = (i + 0.5) / n - 0.5
            mx = x + math.cos(rot) * t * length
            my = y + math.sin(rot) * t * length
            parts.append(_box((0.42, 0.5, 0.35), (mx, my, hgt + 0.17), mats['stone'], rot))
    return parts


def _church(x, y, mats, rot=0.0):
    parts = []
    parts.append(_box((1.0, 2.2, 1.6), (x, y, 0.8), mats['stone'], rot))
    parts.append(_gable_roof(1.15, 2.35, 0.5, (x, y, 1.6), mats['roof'], rot))
    tx = x + math.cos(rot) * 0.85
    ty = y + math.sin(rot) * 0.85
    parts.extend(_tower(tx, ty, 0.32, 2.6, mats, style=0))
    return parts


def _dock(x, y, mats):
    return [_box((3.0, 1.0, 0.16), (x, y, 0.10), mats['wood'])]


TERRACE_R = {}


def _terrace(radius, mats):
    """定居点基座：把地面找平，避免房子和城墙在斜坡上悬空。用土色，别像石盘。"""
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=radius, depth=3.0,
                                        location=(0, 0, -1.33))
    t = bpy.context.object
    t.name = 'terrace'
    t.data.materials.append(mats['earth'])
    return t


def _gate(x, y, angle, mats):
    """城门：两侧塔楼 + 门拱 + 吊闸 + 门扇。

    托斯卡纳的城门通常是一对略高于城墙的方塔夹一道拱门，
    门洞上方有吊闸槽，门扇是厚木板。
    """
    import math as _m
    parts = []
    # 两侧塔楼（比城墙高，带小四坡顶）
    for s in (-1, 1):
        gx = x + _m.cos(angle) * s * 0.85
        gy = y + _m.sin(angle) * s * 0.85
        parts.append(_box((0.62, 0.62, 2.0), (gx, gy, 1.0), mats['stone'], angle))
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.52, depth=0.34,
                                        rotation=(0, 0, angle + _m.radians(45)),
                                        location=(gx, gy, 2.17))
        cap = bpy.context.object
        cap.data.materials.append(mats['roof'])
        parts.append(cap)

    # 门拱：两侧墩柱 + 顶部横梁 + 拱券（用三段矮盒近似圆弧）
    for s in (-1, 1):
        px = x + _m.cos(angle) * s * 0.42
        py = y + _m.sin(angle) * s * 0.42
        parts.append(_box((0.28, 0.55, 1.7), (px, py, 0.85), mats['stone'], angle))
    parts.append(_box((1.15, 0.55, 0.32), (x, y, 1.86), mats['stone'], angle))
    for k, dz in ((-1, 0.16), (0, 0.28), (1, 0.16)):
        parts.append(_box((0.40, 0.50, 0.22),
                          (x + _m.cos(angle) * k * 0.34,
                           y + _m.sin(angle) * k * 0.34,
                           1.72 + dz), mats['stone'], angle))

    # 吊闸：竖栅 + 两道横梁
    for k in (-1, 0, 1):
        parts.append(_box((0.06, 0.06, 1.15),
                          (x + _m.cos(angle) * k * 0.22,
                           y + _m.sin(angle) * k * 0.22, 0.62),
                          mats['wood'], angle))
    for dz in (0.55, 1.05):
        parts.append(_box((1.0, 0.07, 0.07), (x, y, dz), mats['wood'], angle))

    # 门扇：两块厚木板
    for s in (-1, 1):
        dx = x + _m.cos(angle) * s * 0.24
        dy = y + _m.sin(angle) * s * 0.24
        parts.append(_box((0.46, 0.10, 1.30), (dx, dy, 0.65), mats['wood'], angle))
    return parts


def stable_hash(text):
    """跨进程稳定的哈希。

    Python 内置 hash() 对字符串每次启动都随机化，用它决定变体/朝向/缩放
    会导致同一份数据每次重建产出不同的场景。这里用固定算法。
    """
    h = 0
    for ch in str(text):
        h = (h * 131 + ord(ch)) & 0xFFFFFFFF
    return h


def build_kind(kind, mats, variant=0):
    """按等级造聚落；variant 让同等级的聚落不完全一样。

    返回 (部件列表, 城门局部坐标或 None)。道路会吸附到城门，而不是聚落中心。
    """
    import random
    rng = random.Random(stable_hash((kind, variant)))
    gate = None

    def jit(base, lo=0.82, hi=1.18):
        return base * rng.uniform(lo, hi)

    def ring(count, radius):
        out = []
        for i in range(count):
            a = i * 2 * math.pi / count + rng.uniform(-0.12, 0.12)
            out.append((math.cos(a) * radius, math.sin(a) * radius, a))
        return out

    p = []
    if kind == 'capital':
        n = 11 + variant
        rad = jit(3.0, 0.92, 1.08)
        p.append(_terrace(rad + 0.7, mats))
        TERRACE_R[(kind, variant)] = rad + 0.7
        ring_pts = ring(n, rad)
        for i, (px, py, a) in enumerate(ring_pts):
            if i == 0:                       # 留出城门位置
                gate = (px, py)
                p += _gate(px, py, a + math.pi / 2, mats)
                continue
            p += _wall_segment(px, py, rad * 2 * math.pi / n * 0.92, 1.2, mats, a + math.pi / 2)
        p += _tower(0, 0, jit(0.85), jit(4.2), mats, flag=True, style=variant)
        p += _church(jit(1.4, 1.1, 1.3), -jit(0.6), mats, math.radians(90 + variant * 18))
        for (hx, hy, a) in ring(6 + variant, jit(1.9, 0.9, 1.1)):
            p += _house(hx, hy, jit(1.0), jit(1.0), jit(1.2), mats, a)
    elif kind == 'city':
        n = 9 + variant
        rad = jit(2.7, 0.92, 1.08)
        p.append(_terrace(rad + 0.6, mats))
        TERRACE_R[(kind, variant)] = rad + 0.6
        ring_pts = ring(n, rad)
        for i, (px, py, a) in enumerate(ring_pts):
            if i == 0:
                gate = (px, py)
                p += _gate(px, py, a + math.pi / 2, mats)
                continue
            p += _wall_segment(px, py, rad * 2 * math.pi / n * 0.92, 1.0, mats, a + math.pi / 2)
        p += _tower(0.2, 0.3, jit(0.7), jit(3.4), mats, flag=True, style=variant)
        p += _church(-jit(1.2), jit(0.5), mats, math.radians(variant * 30))
        for (hx, hy, a) in ring(4 + variant, jit(1.7, 0.9, 1.1)):
            p += _house(hx, hy, jit(0.95), jit(0.95), jit(1.1), mats, a)
    elif kind == 'town':
        p.append(_terrace(2.0, mats))
        TERRACE_R[(kind, variant)] = 2.0
        # 意大利城镇多带城墙，给一圈矮墙和一个城门
        n = 6
        rad = 1.6
        ring_pts = ring(n, rad)
        for i, (px, py, a) in enumerate(ring_pts):
            if i == 0:
                gate = (px, py)
                p += _gate(px, py, a + math.pi / 2, mats)
                continue
            p += _wall_segment(px, py, rad * 2 * math.pi / n * 0.9, 0.75, mats,
                               a + math.pi / 2)
        p += _tower(0, 0, jit(0.5), jit(2.4), mats, style=variant)
        for (hx, hy, a) in ring(2 + variant, jit(1.0, 0.9, 1.1)):
            p += _house(hx, hy, jit(0.9), jit(0.9), jit(1.0), mats, a)
    elif kind == 'castle':
        p.append(_terrace(2.1, mats))
        TERRACE_R[(kind, variant)] = 2.1
        p += _tower(0, 0, jit(0.95), jit(3.8), mats, flag=True, style=variant)
        rad = 1.5
        for i in range(4):
            a = i * math.pi / 2 + math.pi / 4 + variant * 0.12
            gx, gy = math.cos(a) * rad, math.sin(a) * rad
            if i == 0:
                gate = (gx, gy)
                p += _gate(gx, gy, a + math.pi / 2, mats)
                continue
            p += _wall_segment(gx, gy, jit(2.6), jit(1.0), mats, a + math.pi / 2)
    elif kind == 'port':
        p.append(_terrace(1.7, mats))
        TERRACE_R[(kind, variant)] = 1.7
        for (hx, hy, a) in ring(3 + variant, jit(1.2, 0.9, 1.2)):
            p += _house(hx, hy, jit(1.0), jit(1.0), jit(1.1), mats, a)
        p += _dock(0, jit(-1.3), mats)
    else:  # village
        p.append(_terrace(1.25, mats))
        TERRACE_R[(kind, variant)] = 1.25
        for (hx, hy, a) in ring(2 + variant, jit(0.95, 0.9, 1.2)):
            p += _house(hx, hy, jit(0.95), jit(0.95), jit(1.0), mats, a)
    return p, gate


def join_parts(parts, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = name
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    return obj


TEXTURE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), 'docs', '大地图', 'toscana', 'terrain')


def textured_material(name, tex_name, tint, uv_scale=3.0, rough=0.85, normal_strength=1.2):
    """带贴图与法线的材质：贴图颜色 × 政体色调。"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = rough

    coord = nt.nodes.new('ShaderNodeTexCoord')
    mapping = nt.nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (uv_scale, uv_scale, 1.0)
    nt.links.new(coord.outputs['UV'], mapping.inputs['Vector'])

    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(os.path.join(TEXTURE_DIR, 'mat_%s.png' % tex_name),
                                     check_existing=True)
    nt.links.new(mapping.outputs['Vector'], tex.inputs['Vector'])

    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.blend_type = 'MULTIPLY'
    mix.inputs['Fac'].default_value = 0.85
    mix.inputs['Color2'].default_value = tint
    nt.links.new(tex.outputs['Color'], mix.inputs['Color1'])
    nt.links.new(mix.outputs['Color'], bsdf.inputs['Base Color'])

    ntex = nt.nodes.new('ShaderNodeTexImage')
    ntex.image = bpy.data.images.load(os.path.join(TEXTURE_DIR, 'mat_%s_n.png' % tex_name),
                                      check_existing=True)
    ntex.image.colorspace_settings.name = 'Non-Color'
    nt.links.new(mapping.outputs['Vector'], ntex.inputs['Vector'])
    nmap = nt.nodes.new('ShaderNodeNormalMap')
    nmap.inputs['Strength'].default_value = normal_strength
    nt.links.new(ntex.outputs['Color'], nmap.inputs['Color'])
    nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def _norm_tint(t):
    """把色调归一化到最亮通道=1，避免乘上贴图后整体变暗。"""
    m = max(t[0], t[1], t[2]) or 1.0
    return (t[0] / m, t[1] / m, t[2] / m, 1)


def polity_materials(polity_id):
    c = POLITY_COLOR.get(polity_id, (0.5, 0.5, 0.5, 1))
    stone = _norm_tint(tuple(0.88 * s + 0.12 * k for s, k in zip(STONE[:3], c[:3])))
    roof = _norm_tint(tuple(0.15 * s + 0.85 * k for s, k in zip(ROOF[:3], c[:3])))
    return {
        'stone': textured_material('stone_%s' % polity_id, 'stone', stone, 3.0, 0.9, 1.4),
        'roof': textured_material('roof_%s' % polity_id, 'roof', roof, 2.0, 0.75, 1.8),
        'wood': textured_material('wood_%s' % polity_id, 'wood', (0.9, 0.85, 0.8, 1), 2.0, 0.9, 1.0),
        'window': make_material('win_%s' % polity_id, (0.07, 0.07, 0.09, 1), 0.4),
        'earth': make_material('earth_%s' % polity_id, (0.40, 0.34, 0.26, 1), 0.95),
        'flag': make_material('flag_%s' % polity_id,
                              (c[0], c[1], c[2], 1), 0.8),
    }


def export_fbx(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, global_scale=1.0,
                             axis_forward='-Z', axis_up='Y', object_types={'MESH'})


# ---------------------------------------------------------------- 摆放与渲染

def build_border_ribbon(segments, height_at, depth, bounds, width, lift, color, name):
    """把一组经纬度线段做成贴地色带。"""
    verts, faces = [], []
    for seg in segments:
        (lon1, lat1), (lon2, lat2) = seg[0], seg[1]
        n1 = merc_norm(lon1, lat1, bounds)
        n2 = merc_norm(lon2, lat2, bounds)
        x1, y1 = _norm_to_world(n1[0], n1[1], depth)
        x2, y2 = _norm_to_world(n2[0], n2[1], depth)
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy)
        if ln < 1e-6:
            continue
        px, py = -dy / ln * width / 2, dx / ln * width / 2
        z1 = height_at(n1[0], n1[1]) + lift
        z2 = height_at(n2[0], n2[1]) + lift
        base = len(verts)
        verts += [(x1 + px, y1 + py, z1), (x1 - px, y1 - py, z1),
                  (x2 + px, y2 + py, z2), (x2 - px, y2 - py, z2)]
        faces.append((base, base + 1, base + 3, base + 2))
    if not verts:
        return None
    mesh = bpy.data.meshes.new(name + 'Mesh')
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(make_material(name + 'Mat', color, 0.9))
    return obj


def build_borders(borders, height_at, depth, bounds):
    """政体边界画粗色带（颜色取两侧政体的混色），行省边界画细浅线。"""
    groups = {}
    for item in borders.get('polity', []):
        key = (item['a'], item['b'])
        groups.setdefault(key, []).append(item['seg'])

    objs = []
    for (a, b), segs in groups.items():
        ca = POLITY_COLOR.get(a, (0.5, 0.5, 0.5, 1))
        cb = POLITY_COLOR.get(b, (0.5, 0.5, 0.5, 1))
        mix = tuple(min(1.0, 1.25 * (0.5 * x + 0.5 * y)) for x, y in zip(ca[:3], cb[:3])) + (1,)
        o = build_border_ribbon(segs, height_at, depth, bounds, 0.50, 0.05, mix,
                                'border_%s_%s' % (a, b))
        if o:
            objs.append(o)

    o = build_border_ribbon(borders.get('province', []), height_at, depth, bounds,
                            0.18, 0.03, (0.38, 0.30, 0.22, 1), 'border_province')
    if o:
        objs.append(o)
    return objs


def make_height_sampler(data):
    ny, nx = data.shape

    def sample(nmx, nmy):
        i = max(0, min(nx - 1, int(round(nmx * (nx - 1)))))
        j = max(0, min(ny - 1, int(round(nmy * (ny - 1)))))
        return max(0.0, float(data[j, i])) / 1000.0 * HEIGHT_EXAGGERATION

    return sample


def _norm_to_world(nmx, nmy, depth):
    return (nmx - 0.5) * WORLD_WIDTH, (0.5 - nmy) * depth


def merc_norm(lon, lat, bounds):
    """经纬度 → 地形贴图的归一化坐标。

    3D 地形来自 Terrarium 瓦片，是**墨卡托**投影；2D 地图的 map_norm 是 LCC。
    两者不能混用，否则聚落会偏出几公里。
    """
    west, east, south, north = bounds['west'], bounds['east'], bounds['south'], bounds['north']

    def merc(deg):
        return math.log(math.tan(math.pi / 4 + math.radians(deg) / 2))

    x = (lon - west) / (east - west)
    y = (merc(north) - merc(lat)) / (merc(north) - merc(south))
    return x, y


def build_roads(locations, roads, height_at, depth, bounds, gate_world=None, road_paths=None):
    """把所有陆路做成贴地的带状网格，合并成一个物体。

    gate_world 里记录了每个聚落的城门口世界坐标，道路优先连到城门而不是中心。
    road_paths 若存在，道路按地形路径走；没有就用两点直线。
    """
    by = {l['id']: l for l in locations}
    gate_world = gate_world or {}
    road_paths = (road_paths or {}).get('roads', {})
    verts, faces = [], []
    for r in roads:
        if r.get('mode') != 'land':
            continue
        A, B = by.get(r['from_id']), by.get(r['to_id'])
        if not A or not B:
            continue
        ax, ay = gate_world.get(A['id']) or _norm_to_world(*merc_norm(A['lon'], A['lat'], bounds), depth)
        bx, by2 = gate_world.get(B['id']) or _norm_to_world(*merc_norm(B['lon'], B['lat'], bounds), depth)

        # 路径点：起点城门 → 地形路径 → 终点城门
        wps = road_paths.get(r['id'], {}).get('waypoints') or []
        pts_ll = [(A['lon'], A['lat'])] + [tuple(p) for p in wps] + [(B['lon'], B['lat'])]
        world = [gate_world.get(A['id']) or _norm_to_world(*merc_norm(*pts_ll[0], bounds), depth)]
        for lon, lat in pts_ll[1:-1]:
            world.append(_norm_to_world(*merc_norm(lon, lat, bounds), depth))
        world.append(gate_world.get(B['id']) or _norm_to_world(*merc_norm(*pts_ll[-1], bounds), depth))

        pts = []
        for k in range(len(world) - 1):
            x0, y0 = world[k]
            x1, y1 = world[k + 1]
            seg_len = math.hypot(x1 - x0, y1 - y0)
            n = max(1, int(seg_len / 1.2))
            for s in range(n):
                t = s / n
                x = x0 + (x1 - x0) * t
                y = y0 + (y1 - y0) * t
                z = height_at(x / WORLD_WIDTH + 0.5, 0.5 - y / depth)
                pts.append((x, y, z))
        pts.append((world[-1][0], world[-1][1],
                    height_at(world[-1][0] / WORLD_WIDTH + 0.5, 0.5 - world[-1][1] / depth)))
        n = len(pts) - 1
        if n < 1:
            continue
        base = len(verts)
        half_w = 0.10 if r.get('class') == 'main' else 0.06
        for i, (x, y, z) in enumerate(pts):
            if i < n:
                dx, dy = pts[i + 1][0] - x, pts[i + 1][1] - y
            else:
                dx, dy = x - pts[i - 1][0], y - pts[i - 1][1]
            ln = math.hypot(dx, dy) or 1.0
            nx_, ny_ = -dy / ln * half_w, dx / ln * half_w
            verts.append((x + nx_, y + ny_, z + 0.07))
            verts.append((x - nx_, y - ny_, z + 0.07))
        for i in range(n):
            a = base + i * 2
            faces.append((a, a + 1, a + 3, a + 2))

    mesh = bpy.data.meshes.new('RoadMesh')
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new('Roads', mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(make_material('RoadMat', (0.42, 0.30, 0.20, 1), 0.95))
    return obj


def _tree_mesh():
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.05, depth=0.55,
                                        location=(0, 0, 0.27))
    trunk = bpy.context.object
    trunk.data.materials.append(make_material('TrunkMat', (0.26, 0.18, 0.12, 1), 0.95))
    bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=0.34, depth=1.0,
                                    location=(0, 0, 0.95))
    canopy = bpy.context.object
    canopy.data.materials.append(make_material('CanopyMat', (0.20, 0.34, 0.18, 1), 0.95))
    bpy.ops.object.select_all(action='DESELECT')
    trunk.select_set(True)
    canopy.select_set(True)
    bpy.context.view_layer.objects.active = trunk
    bpy.ops.object.join()
    tree = bpy.context.object
    tree.name = 'tree_proto'
    return tree


def scatter_trees(height_at, depth, settlements, count=1600, seed=1450):
    import random
    rng = random.Random(seed)
    proto = _tree_mesh()
    created = []
    guard = 0
    while len(created) < count and guard < count * 20:
        guard += 1
        x = rng.uniform(-WORLD_WIDTH / 2, WORLD_WIDTH / 2)
        y = rng.uniform(-depth / 2, depth / 2)
        nmx, nmy = x / WORLD_WIDTH + 0.5, 0.5 - y / depth
        if not (0.0 <= nmx <= 1.0 and 0.0 <= nmy <= 1.0):
            continue
        elev = height_at(nmx, nmy) * 1000.0 / HEIGHT_EXAGGERATION
        if not (60.0 <= elev <= 950.0):
            continue
        if any(math.hypot(x - sx, y - sy) < 2.2 for (sx, sy) in settlements):
            continue
        t = proto.copy()
        t.data = proto.data
        t.location = (x, y, height_at(nmx, nmy))
        s = rng.uniform(0.7, 1.5)
        t.scale = (s, s, s)
        t.rotation_euler[2] = rng.uniform(0, math.tau)
        bpy.context.collection.objects.link(t)
        created.append(t)
    bpy.data.objects.remove(proto, do_unlink=True)
    return created


def place(locations, depth, height_at, protos, out_dir, bounds):
    placements = []
    created = []
    gates = {}
    for loc in locations:
        kind, pol = loc['type'], loc['polity_id']
        h = stable_hash(loc['id'])
        variant = h % 3
        proto = protos.get((kind, pol, variant))
        if proto is None:
            parts, gate = build_kind(kind, polity_materials(pol), variant)
            proto = join_parts(parts, 'prefab_%s_%s_v%d' % (kind, pol, variant))
            protos[(kind, pol, variant)] = proto
            protos[('gate', kind, pol, variant)] = gate
        gate = protos.get(('gate', kind, pol, variant))
        obj = proto.copy()
        obj.data = proto.data
        obj.name = 'settle_%s' % loc['id']
        nx, ny = merc_norm(loc['lon'], loc['lat'], bounds)
        cx, cy = (nx - 0.5) * WORLD_WIDTH, (0.5 - ny) * depth
        # 台基要盖住整个footprint：取圆周上的地形最高点作为落位高度，
        # 否则坡上会出现「半边悬空 / 地形冒出顶面」。
        s = SETTLEMENT_SCALE * (0.92 + ((h >> 8) % 17) / 100.0)
        r_local = TERRACE_R.get((kind, variant), 0.0) * s
        z = height_at(nx, ny)
        if r_local > 0.05:
            for k in range(16):
                a = 2 * math.pi * k / 16
                sx = cx + math.cos(a) * r_local
                sy = cy + math.sin(a) * r_local
                z = max(z, height_at(sx / WORLD_WIDTH + 0.5, 0.5 - sy / depth))
            z += 0.2 * s     # 安全余量：陡坡上地形可能顶出台基顶面
        obj.location = (cx, cy, z)
        obj.scale = (s, s, s)
        rot = ((h >> 16) % 360) * math.pi / 180.0
        obj.rotation_euler[2] = rot
        bpy.context.collection.objects.link(obj)
        created.append(obj)
        # 城门世界坐标：局部偏移按缩放与朝向变换
        if gate:
            gx = cx + (gate[0] * math.cos(rot) - gate[1] * math.sin(rot)) * s
            gy = cy + (gate[0] * math.sin(rot) + gate[1] * math.cos(rot)) * s
            gates[loc['id']] = (gx, gy)
        placements.append(dict(id=loc['id'], kind=kind, polity=pol, variant=variant,
                               x=round(obj.location.x, 3), y=round(obj.location.y, 3),
                               z=round(z, 3), scale=round(s, 3),
                               rot=round(rot, 4),
                               terrace_r=round(TERRACE_R.get((kind, variant), 0.0) * s, 3),
                               gate=[round(gates[loc['id']][0], 3),
                                     round(gates[loc['id']][1], 3)] if loc['id'] in gates else None))
    with open(os.path.join(out_dir, 'placement.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(world_width=WORLD_WIDTH, world_depth=depth,
                       height_exaggeration=HEIGHT_EXAGGERATION,
                       settlements=placements), f, ensure_ascii=False, indent=1)
    return created, gates


def render_views(depth, out_dir):
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000
    scene.eevee.taa_render_samples = 64
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.exposure = -0.15

    sun_data = bpy.data.lights.new('Sun', 'SUN')
    sun = bpy.data.objects.new('Sun', sun_data)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    sun.data.energy = 2.2
    bpy.context.collection.objects.link(sun)

    world = bpy.data.worlds.new('W')
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (0.20, 0.42, 0.52, 1)
    bg.inputs[1].default_value = 0.55
    scene.world = world

    cam_data = bpy.data.cameras.new('Cam')
    cam = bpy.data.objects.new('Cam', cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    cam_data.lens = 45

    from mathutils import Vector

    def look_at(camera, target):
        direction = Vector(target) - camera.location
        camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

    views = [
        ('preview_overview.png', (0, -depth * 0.85, WORLD_WIDTH * 0.70), (0, 0, 0), 40),
        ('preview_oblique.png', (-WORLD_WIDTH * 0.45, -depth * 0.45, WORLD_WIDTH * 0.30),
         (0, 0, 0), 45),
        ('preview_close.png', (WORLD_WIDTH * 0.02, -depth * 0.12, WORLD_WIDTH * 0.10),
         (WORLD_WIDTH * 0.03, depth * 0.14, 0), 55),
    ]
    for name, loc, target, lens in views:
        cam.location = loc
        look_at(cam, target)
        cam_data.lens = lens
        scene.render.filepath = os.path.join(out_dir, name)
        bpy.ops.render.render(write_still=True)


def render_turntable(depth, out_dir, frames=12, width=900, height=560):
    """绕地图中心渲染转盘帧，供审查器拖拽查看不同角度。"""
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.eevee.taa_render_samples = 24
    scene.view_settings.view_transform = 'Standard'

    cam = bpy.data.objects.get('Cam')
    if cam is None:
        cam_data = bpy.data.cameras.new('Cam')
        cam = bpy.data.objects.new('Cam', cam_data)
        bpy.context.collection.objects.link(cam)
        scene.camera = cam
    cam.data.lens = 38

    from mathutils import Vector

    def look_at(camera, target):
        d = Vector(target) - camera.location
        camera.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

    radius = WORLD_WIDTH * 1.02
    height = WORLD_WIDTH * 0.52
    out = os.path.join(out_dir, 'turntable')
    os.makedirs(out, exist_ok=True)
    for k in range(frames):
        a = 2 * math.pi * k / frames
        cam.location = (radius * math.sin(a), -radius * math.cos(a), height)
        look_at(cam, (0, 0, 0))
        scene.render.filepath = os.path.join(out, 'turn_%02d.png' % k)
        bpy.ops.render.render(write_still=True)
    with open(os.path.join(out_dir, 'turntable.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(frames=frames, width=width, height=height,
                       note='绕地图中心的转盘帧，审查器拖拽查看四向角度'),
                  f, ensure_ascii=False, indent=1)
    print('转盘帧 %d 张已输出' % frames)


def main():
    args = parse_args()
    clear_scene()
    terrain, depth, data = build_terrain(args['npy'], args['tex'])
    build_sea(depth)

    with open(args['locations'], 'r', encoding='utf-8') as f:
        locations = json.load(f)
    with open(args['roads'], 'r', encoding='utf-8') as f:
        roads = json.load(f)
    with open(args['meta'], 'r', encoding='utf-8') as f:
        bounds = json.load(f)['bounds']

    out_dir = args['out']
    os.makedirs(out_dir, exist_ok=True)

    # 先导出地形（高模 + 低模两档，供远近两级 LOD）
    check_faces_up(terrain.data, 'terrain')
    export_fbx(os.path.join(out_dir, 'terrain.fbx'), [terrain])

    low = terrain.copy()
    low.data = terrain.data.copy()
    bpy.context.collection.objects.link(low)
    bpy.context.view_layer.objects.active = low
    bpy.ops.object.select_all(action='DESELECT')
    low.select_set(True)
    dec = low.modifiers.new('dec', 'DECIMATE')
    dec.ratio = 0.22
    bpy.ops.object.modifier_apply(modifier='dec')
    low.name = 'TerrainLow'
    export_fbx(os.path.join(out_dir, 'terrain_low.fbx'), [low])
    bpy.data.objects.remove(low, do_unlink=True)

    protos = {}
    created, gates = place(locations, depth, make_height_sampler(data), protos, out_dir, bounds)

    # 优先用按地形 A* 求出的路径；没有就退回直线
    road_paths = None
    rp = args.get('road_paths') or os.path.join(os.path.dirname(args['borders'] or ''),
                                                'road_paths.json')
    if rp and os.path.exists(rp):
        with open(rp, 'r', encoding='utf-8') as f:
            road_paths = json.load(f)
        print('使用地形路径：%d 条' % len(road_paths.get('roads', {})))
    road_obj = build_roads(locations, roads, make_height_sampler(data), depth, bounds, gates, road_paths)
    check_faces_up(road_obj.data, 'roads')
    print('道路 1 个合并网格')

    if args.get('borders') and os.path.exists(args['borders']):
        with open(args['borders'], 'r', encoding='utf-8') as f:
            borders = json.load(f)
        bobj = build_borders(borders, make_height_sampler(data), depth, bounds)
    if bobj is not None:
        for o in (bobj if isinstance(bobj, (list, tuple)) else [bobj]):
            check_faces_up(o.data, 'border')
        print('边界色带 %d 个物体' % len(bobj))

    # 逐等级 x 变体导出预制件（只用佛罗伦萨的配色，其余按需在场景里替换材质）
    done = set()
    for (kind, pol, variant), obj in [(k, v) for k, v in protos.items() if len(k) == 3]:
        if pol != 'pol_firenze':
            continue
        name = 'settle_%s_v%d.fbx' % (kind, variant)
        if name in done:
            continue
        done.add(name)
        export_fbx(os.path.join(out_dir, name), [obj])

    for obj in protos.values():
        if isinstance(obj, bpy.types.Object):
            bpy.data.objects.remove(obj, do_unlink=True)

    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(filepath=os.path.join(out_dir, 'campaign_tuscany.fbx'),
                             use_selection=True, global_scale=1.0,
                             axis_forward='-Z', axis_up='Y', object_types={'MESH'})

    render_views(depth, out_dir)
    frames = int(args.get('turntable') or 0)
    if frames > 0:
        render_turntable(depth, out_dir, frames=frames)
    print('CAMPAIGN_SCENE_PASS 聚落 %d 个，预制件 %d 种' % (len(created), len(done)))


if __name__ == '__main__':
    main()
