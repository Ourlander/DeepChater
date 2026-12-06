# -*- coding: utf-8 -*-
"""在 Blender 里生成托斯卡纳战略沙盘的三维场景。

组成：
  1. 地形网格：从真实高程 heightmap.npy 生成，UV 贴 toscana_1450.png
  2. 海平面
  3. 聚落模型：按等级生成低多边形聚落，放在 location 的 map_norm 位置
  4. 预览渲染

用法（在 Blender 中）：
  blender.exe --background --factory-startup --python tools/map/build_campaign_scene.py -- \
      --npy docs/大地图/toscana/terrain/heightmap.npy \
      --tex docs/大地图/toscana/art/toscana_1450.png \
      --meta docs/大地图/toscana/terrain/heightmap_meta.json \
      --locations docs/大地图/toscana/data/locations.json \
      --polities docs/大地图/toscana/data/polities.json \
      --out docs/大地图/toscana/campaign
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

# ---------------------------------------------------------------- 参数

WORLD_WIDTH = 250.0      # 世界宽度 250 单位 ≈ 250 km（1 单位 = 1 km）
HEIGHT_EXAGGERATION = 2.0
GRID_X = 220             # 地形网格分辨率
SETTLEMENT_SCALE = 1.2   # 聚落整体放大倍数（战略地图上要看得见）

POLITY_COLOR = {
    'pol_firenze': (0.62, 0.18, 0.20, 1),
    'pol_siena': (0.18, 0.32, 0.52, 1),
    'pol_lucca': (0.52, 0.42, 0.20, 1),
    'pol_piombino': (0.24, 0.42, 0.30, 1),
    'pol_malaspina': (0.38, 0.30, 0.46, 1),
}
STONE = (0.62, 0.58, 0.50, 1)
ROOF = (0.55, 0.26, 0.18, 1)
WALL_STONE = (0.56, 0.52, 0.45, 1)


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


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_material(name, color, rough=0.85):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = color
    bsdf.inputs['Roughness'].default_value = rough
    return mat


# ---------------------------------------------------------------- 地形

def build_terrain(npy_path, tex_path, width=WORLD_WIDTH, grid=GRID_X):
    hm = np.load(npy_path)
    h, w = hm.shape
    step = max(1, int(round(w / grid)))
    data = hm[::step, ::step].astype(np.float32)
    ny, nx = data.shape

    aspect = (h / w)
    depth = width * aspect

    verts = []
    for j in range(ny):
        for i in range(nx):
            x = (i / (nx - 1) - 0.5) * width
            y = (0.5 - j / (ny - 1)) * depth
            z = data[j, i] / 1000.0 * HEIGHT_EXAGGERATION
            verts.append((x, y, z))

    faces = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            faces.append((a, a + 1, a + nx + 1, a + nx))

    mesh = bpy.data.meshes.new('TerrainMesh')
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    uv_layer = mesh.uv_layers.new(name='UVMap')
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            i = vi % nx
            j = vi // nx
            uv_layer.data[li].uv = (i / (nx - 1), 1.0 - j / (ny - 1))

    obj = bpy.data.objects.new('Terrain', mesh)
    bpy.context.collection.objects.link(obj)

    mat = bpy.data.materials.new('TerrainMat')
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = 0.9
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(tex_path, check_existing=True)
    tex.interpolation = 'Linear'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    mesh.materials.append(mat)

    smooth = mesh
    for p in smooth.polygons:
        p.use_smooth = True
    return obj, width, depth, data


def build_sea(width, depth):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    sea = bpy.context.object
    sea.name = 'Sea'
    sea.scale = (width * 1.15, depth * 1.15, 1)
    mat = make_material('SeaMat', (0.16, 0.30, 0.38, 1), rough=0.25)
    sea.data.materials.append(mat)
    return sea


# ---------------------------------------------------------------- 聚落

def box(name, size, loc, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = size
    o.data.materials.append(mat)
    return o


def house(x, y, w, d, hgt, stone_mat, roof_mat, rot=0.0):
    parts = []
    b = box('h', (w, d, hgt), (x, y, hgt / 2), stone_mat)
    b.rotation_euler[2] = rot
    parts.append(b)
    # 双坡屋顶：用一个压扁的立方体旋转 45° 近似
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=max(w, d) * 0.78,
                                    depth=hgt * 0.55, location=(x, y, hgt + hgt * 0.26))
    r = bpy.context.object
    r.name = 'r'
    r.rotation_euler[2] = math.radians(45) + rot
    r.data.materials.append(roof_mat)
    parts.append(r)
    return parts


def tower(x, y, r, hgt, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=r, depth=hgt, location=(x, y, hgt / 2))
    t = bpy.context.object
    t.data.materials.append(mat)
    return t


def build_settlement(kind, mats):
    """在原点造一个聚落，返回所有部件的列表。材质已按政体调过色。"""
    stone, roof = mats['stone'], mats['roof']
    parts = []
    if kind in ('capital', 'city'):
        # 城墙环
        n = 10
        rad = 3.2
        for i in range(n):
            a = i * 2 * math.pi / n
            px, py = math.cos(a) * rad, math.sin(a) * rad
            b = box('wall', (1.5, 0.45, 1.0), (px, py, 0.5), stone)
            b.rotation_euler[2] = a
            parts.append(b)
        parts.append(tower(0, 0, 1.0, 4.5, stone))
        for i in range(6):
            a = i * math.pi / 3
            parts.extend(house(math.cos(a) * 1.8, math.sin(a) * 1.8,
                               1.1, 1.1, 1.3, stone, roof, rot=a))
    elif kind == 'town':
        parts.append(tower(0, 0, 0.7, 3.0, stone))
        for i in range(4):
            a = i * math.pi / 2
            parts.extend(house(math.cos(a) * 1.5, math.sin(a) * 1.5,
                               1.0, 1.0, 1.2, stone, roof, rot=a))
    elif kind == 'castle':
        parts.append(tower(0, 0, 1.1, 4.0, stone))
        for i in range(4):
            a = i * math.pi / 2 + math.pi / 4
            b = box('wall', (2.6, 0.4, 0.8), (math.cos(a) * 1.7, math.sin(a) * 1.7, 0.4), stone)
            b.rotation_euler[2] = a + math.pi / 2
            parts.append(b)
    elif kind == 'port':
        for i in range(3):
            parts.extend(house(-1.6 + i * 1.6, 0.6, 1.0, 1.0, 1.1, stone, roof))
        b = box('dock', (3.6, 1.0, 0.15), (0, -1.2, 0.08), mats['wood'])
        parts.append(b)
    else:  # village
        for i in range(2):
            parts.extend(house(-0.9 + i * 1.8, 0, 0.9, 0.9, 1.0, stone, roof))
    return parts


def join_parts(parts, name):
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = name
    return obj


def polity_materials(polity_id):
    """按政体给石头与屋顶调色：屋顶明显带政体色，墙体接近石色。"""
    color = POLITY_COLOR.get(polity_id, (0.5, 0.5, 0.5, 1))
    stone = tuple(0.78 * s + 0.22 * c for s, c in zip(STONE[:3], color[:3])) + (1,)
    roof = tuple(0.25 * s + 0.75 * c for s, c in zip(ROOF[:3], color[:3])) + (1,)
    return {
        'stone': make_material('stone_%s' % polity_id, stone),
        'roof': make_material('roof_%s' % polity_id, roof),
        'wood': make_material('wood_%s' % polity_id, (0.35, 0.25, 0.16, 1)),
    }


def make_height_sampler(data, depth):
    ny, nx = data.shape

    def sample(nmx, nmy):
        i = int(round(nmx * (nx - 1)))
        j = int(round(nmy * (ny - 1)))
        i = max(0, min(nx - 1, i))
        j = max(0, min(ny - 1, j))
        return float(data[j, i]) / 1000.0 * HEIGHT_EXAGGERATION

    return sample


def place_settlements(locations, width, depth, height_at):
    proto = {}
    created = []
    for loc in locations:
        kind = loc['type']
        key = (kind, loc['polity_id'])
        if key not in proto:
            parts = build_settlement(kind, polity_materials(loc['polity_id']))
            proto[key] = join_parts(parts, 'proto_%s_%s' % (kind, loc['polity_id']))

        base = proto[key]
        obj = base.copy()
        obj.data = base.data
        obj.name = 'settle_%s' % loc['id']
        nx, ny = loc['map_norm']
        obj.location = ((nx - 0.5) * width, (0.5 - ny) * depth, height_at(nx, ny))
        s = SETTLEMENT_SCALE * (1.0 if kind in ('capital', 'city') else 0.85)
        obj.scale = (s, s, s)
        bpy.context.collection.objects.link(obj)
        created.append(obj)

    for p in proto.values():
        bpy.data.objects.remove(p, do_unlink=True)
    return created


# ---------------------------------------------------------------- 渲染与导出

def setup_render(width, depth, out_png):
    cam_data = bpy.data.cameras.new('Cam')
    cam = bpy.data.objects.new('Cam', cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = (0, -depth * 0.75, width * 0.55)
    cam.rotation_euler = (math.radians(58), 0, 0)
    cam.data.lens = 50
    bpy.context.scene.camera = cam

    sun_data = bpy.data.lights.new('Sun', 'SUN')
    sun = bpy.data.objects.new('Sun', sun_data)
    sun.rotation_euler = (math.radians(52), 0, math.radians(-40))
    sun.data.energy = 3.0
    bpy.context.collection.objects.link(sun)

    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000
    scene.render.filepath = out_png
    scene.world = bpy.data.worlds.new('W')
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (0.55, 0.65, 0.75, 1)
    bg.inputs[1].default_value = 1.0
    bpy.ops.render.render(write_still=True)


def export(path, width, depth):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(
        filepath=path,
        use_selection=True,
        global_scale=1.0,
        axis_forward='-Z',
        axis_up='Y',
        object_types={'MESH', 'EMPTY'},
        mesh_smooth_type='FACE',
    )


def main():
    args = parse_args()
    clear_scene()
    terrain, width, depth, hm = build_terrain(args['npy'], args['tex'])
    build_sea(width, depth)

    with open(args['locations'], 'r', encoding='utf-8') as f:
        locations = json.load(f)
    placed = place_settlements(locations, width, depth, make_height_sampler(hm, depth))

    out_dir = args['out']
    os.makedirs(out_dir, exist_ok=True)
    export(os.path.join(out_dir, 'campaign_tuscany.fbx'), width, depth)
    setup_render(width, depth, os.path.join(out_dir, 'preview.png'))

    with open(os.path.join(out_dir, 'placement.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(
            world_width=width, world_depth=depth,
            height_exaggeration=HEIGHT_EXAGGERATION,
            settlement_scale=SETTLEMENT_SCALE,
            terrain_grid=[terrain.data.vertices.__len__()],
            count=len(placed),
        ), f, ensure_ascii=False, indent=1)
    print('CAMPAIGN_SCENE_PASS 聚落 %d 个' % len(placed))


if __name__ == '__main__':
    main()
