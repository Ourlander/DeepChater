"""Run with portable Blender: --background --python tools/build_village_assets.py."""
import math
import random
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets" / "models"
SOURCE = ROOT.parent / "art-source"
OUTPUT.mkdir(parents=True, exist_ok=True)
SOURCE.mkdir(parents=True, exist_ok=True)
random.seed(1450)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)


def material(name, asset=None, color=(0.4, 0.4, 0.4, 1), scale=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = color
    shader.inputs["Roughness"].default_value = 0.85
    if asset:
        coord = nodes.new("ShaderNodeTexCoord")
        mapping = nodes.new("ShaderNodeVectorMath")
        mapping.operation = "SCALE"
        mapping.inputs[3].default_value = scale
        mat.node_tree.links.new(coord.outputs["UV"], mapping.inputs[0])
        for channel, target in [("albedo", "Base Color"), ("roughness", "Roughness"), ("normal", "Normal")]:
            tex = nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images.load(str(ROOT / "assets" / "textures" / asset / f"{channel}.jpg"))
            if channel != "albedo":
                tex.image.colorspace_settings.name = "Non-Color"
            mat.node_tree.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
            if channel == "normal":
                normal = nodes.new("ShaderNodeNormalMap")
                normal.inputs["Strength"].default_value = 0.65
                mat.node_tree.links.new(tex.outputs["Color"], normal.inputs["Color"])
                mat.node_tree.links.new(normal.outputs["Normal"], shader.inputs[target])
            else:
                mat.node_tree.links.new(tex.outputs["Color"], shader.inputs[target])
    return mat


wall = material("Weathered lime and stone", "plastered_stone_wall")
timber = material("Aged chestnut timber", "medieval_wood")
tiles = [material(f"Terracotta {i}", color=(0.28 + i * 0.024, 0.095 + i * 0.009, 0.053 + i * 0.005, 1)) for i in range(6)]
stone = material("Cut limestone", color=(0.47, 0.46, 0.40, 1))
iron = material("Black iron", color=(0.065, 0.072, 0.068, 1))
iron.node_tree.nodes.get("Principled BSDF").inputs["Metallic"].default_value = 0.65
fabric = material("Linen", color=(0.57, 0.55, 0.43, 1))
clay = material("Earthenware", color=(0.34, 0.17, 0.11, 1))


def cube(name, pos, size, mat, bevel=0.025, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if rot:
        obj.rotation_euler = rot
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Worn edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return obj


def cylinder(name, pos, radius, depth, mat, vertices=20):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=pos)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    bevel = obj.modifiers.new("Worn edges", "BEVEL")
    bevel.width = 0.015
    bevel.segments = 2
    return obj


def beam(name, start, end, width, mat):
    a, b = Vector(start), Vector(end)
    obj = cube(name, (a + b) / 2, (width, width, (b - a).length), mat)
    obj.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    return obj


def barrel(pos, radius=0.34, height=0.85):
    x, y, z = pos
    for i in range(18):
        angle = i * math.tau / 18
        obj = cube("Individual barrel stave", (x + math.cos(angle) * radius, y + math.sin(angle) * radius, z + height / 2),
                   (0.105, 0.055, height), timber, 0.01)
        obj.rotation_euler.z = angle + math.pi / 2
    cylinder("Barrel lid", (x, y, z + height - 0.03), radius, 0.05, timber)
    for h in [0.13, height - 0.13]:
        bpy.ops.mesh.primitive_torus_add(major_radius=radius + 0.02, minor_radius=0.022,
                                      major_segments=24, minor_segments=6, location=(x, y, z + h))
        bpy.context.object.name = "Forged barrel hoop"
        bpy.context.object.data.materials.append(iron)


# Blender coordinates: X width, Y depth, Z up. Front facade faces -Y.
cube("Rear masonry", (0, 2.35, 1.7), (5.5, 0.3, 3.4), wall)
for side in [-1, 1]:
    cube("Side masonry", (side * 2.6, 0, 1.7), (0.3, 4.7, 3.4), wall)
    cube("Door flank", (side * 1.68, -2.35, 1.7), (2.14, 0.3, 3.4), wall)
cube("Door lintel masonry", (0, -2.35, 2.84), (1.23, 0.3, 1.12), wall)
cube("Interior flagstone floor", (0, 0, 0.015), (5.2, 4.7, 0.03), stone)

# Triangular gables, with real silhouettes instead of roof slabs floating over cubes.
for y in [-2.35, 2.35]:
    verts = [(-2.75, y, 3.4), (2.75, y, 3.4), (0, y, 5.05)]
    mesh = bpy.data.meshes.new("Gable masonry mesh")
    mesh.from_pydata(verts, [], [(0, 1, 2)] if y < 0 else [(2, 1, 0)])
    obj = bpy.data.objects.new("Gable", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(wall)
    solid = obj.modifiers.new("Masonry thickness", "SOLIDIFY")
    solid.thickness = 0.2

for side in [-1, 1]:
    for j in range(8):
        cube("Door jamb stone", (side * 0.68, -2.54, 0.14 + j * 0.27), (0.22, 0.34, 0.245), stone, 0.018)
    for j in range(12):
        for y in [-2.52, 2.52]:
            cube("Corner quoin", (side * 2.61, y, 0.14 + j * 0.28),
                 (0.3 if j % 2 else 0.44, 0.34, 0.25), stone, 0.018)
cube("Heavy lintel", (0, -2.53, 2.28), (1.65, 0.38, 0.24), stone)
cube("Door threshold", (0, -2.60, 0.035), (1.45, 0.55, 0.07), stone)
# Open door rests beside the jamb; doorway stays passable.
door = cube("Open plank door", (-0.73, -1.8, 1.05), (0.08, 1.1, 2.08), timber)
for h in [0.4, 1.65]:
    cube("Door iron strap", (-0.78, -1.8, h), (0.035, 0.95, 0.055), iron, 0.005)

for x in [-1.7, 1.7]:
    cube("Recessed window", (x, -2.515, 2.58), (0.81, 0.035, 0.88), iron, 0.0)
    for side in [-1, 1]:
        cube("Window jamb", (x + side * 0.47, -2.55, 2.58), (0.16, 0.24, 1.12), stone)
        cube("Window shutter", (x + side * 0.28, -2.58, 2.58), (0.25, 0.07, 0.86), timber, 0.015)
    cube("Window sill", (x, -2.62, 2.06), (1.15, 0.44, 0.13), stone)
    cube("Window lintel", (x, -2.55, 3.09), (1.1, 0.26, 0.15), stone)
    beam("Window crossbar", (x, -2.57, 2.15), (x, -2.57, 3.02), 0.045, iron)
    cube("Shutter brace", (x, -2.63, 2.35), (0.78, 0.04, 0.06), timber)

pitch = math.atan2(1.65, 3.0)
for side in [-1, 1]:
    cube("Roof underlay", (side * 1.5, 0, 4.25), (3.5, 5.8, 0.1), timber, 0.01, (0, side * pitch, 0))
    beam("Eaves fascia", (side * 3.05, -2.95, 3.39), (side * 3.05, 2.95, 3.39), 0.16, timber)
    for y in [-2.8, -1.7, -0.6, 0.5, 1.6, 2.7]:
        beam("Exposed rafter", (0, y, 4.99), (side * 3.08, y, 3.32), 0.13, timber)
    # Curved overlapping coppi tiles, combined later into material batches.
    for row in range(11):
        x = side * (0.13 + row * 0.277)
        z = 5.12 - abs(x) * math.tan(pitch)
        for col in range(23):
            y = -2.85 + col * 0.255
            vertices = []
            for end in [0, 1]:
                for arc in range(7):
                    a = arc * math.pi / 6
                    vertices.append((x + side * end * 0.39,
                                     y + math.cos(a) * 0.143,
                                     z - end * 0.39 * math.tan(pitch) + math.sin(a) * 0.085))
            faces = [(j, j + 1, j + 8, j + 7) for j in range(6)]
            mesh = bpy.data.meshes.new("Coppo")
            mesh.from_pydata(vertices, [], faces)
            mesh.update()
            obj = bpy.data.objects.new("Curved roof tile", mesh)
            bpy.context.collection.objects.link(obj)
            obj.data.materials.append(random.choice(tiles))
for y in [-2.8 + j * 0.3 for j in range(20)]:
    obj = cylinder("Ridge cap", (0, y, 5.13), 0.15, 0.34, tiles[2], 12)
    obj.rotation_euler.x = math.pi / 2

cube("Chimney shaft", (1.4, 0.8, 4.9), (0.55, 0.65, 1.65), wall)
cube("Chimney cap", (1.4, 0.8, 5.75), (0.78, 0.88, 0.16), stone)
cube("Chimney opening", (1.4, 0.8, 5.84), (0.38, 0.45, 0.015), iron, 0)
for y in [-1.8, -0.6, 0.6, 1.8]:
    beam("Interior ceiling beam", (-2.45, y, 3.22), (2.45, y, 3.22), 0.18, timber)
cube("Oak table top", (1.45, 0.75, 0.8), (1.5, 0.8, 0.12), timber)
for x in [0.85, 2.05]:
    for y in [0.47, 1.03]:
        cube("Table leg", (x, y, 0.4), (0.1, 0.1, 0.8), timber)
cube("Bench seat", (1.45, -0.05, 0.43), (1.55, 0.3, 0.1), timber)
for x in [0.85, 2.05]:
    cube("Bench leg", (x, -0.05, 0.21), (0.15, 0.28, 0.42), timber)
barrel((-1.9, 1.65, 0.03))
barrel((-1.15, 1.8, 0.03), 0.25, 0.6)
cube("Bed frame", (-1.55, -0.1, 0.25), (1.1, 1.9, 0.3), timber)
cube("Straw mattress", (-1.55, -0.1, 0.47), (1.0, 1.8, 0.2), fabric, 0.08)
cube("Linen pillow", (-1.55, 0.5, 0.61), (0.65, 0.4, 0.16), fabric, 0.07)

# Batch coppi by material; preserve named editable parts in the .blend.
for mat in tiles:
    bpy.ops.object.select_all(action="DESELECT")
    selected = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith("Curved roof tile") and o.data.materials[0] == mat]
    for obj in selected:
        obj.select_set(True)
    if selected:
        bpy.context.view_layer.objects.active = selected[0]
        bpy.ops.object.join()
        bpy.context.object.name = f"Roof tiles {mat.name}"

bpy.ops.object.select_all(action="SELECT")
bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(island_margin=0.02)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE / "tuscan_cottage.blend"))
# Apply edge modifiers, then batch export by material without flattening the source.
for obj in list(bpy.context.scene.objects):
    if obj.type == "MESH":
        bpy.context.view_layer.objects.active = obj
        for modifier in list(obj.modifiers):
            bpy.ops.object.modifier_apply(modifier=modifier.name)
for mat in list(bpy.data.materials):
    selected = [o for o in bpy.context.scene.objects if o.type == "MESH" and len(o.data.materials) == 1 and o.data.materials[0] == mat]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in selected:
        obj.select_set(True)
    if selected:
        bpy.context.view_layer.objects.active = selected[0]
        bpy.ops.object.join()
        bpy.context.object.name = mat.name
bpy.ops.export_scene.gltf(filepath=str(OUTPUT / "tuscan_cottage.glb"), export_format="GLB", export_apply=True)
print("COTTAGE_EXPORT_OK")
import sys
if "--cottage-only" in sys.argv:
    sys.exit(0)

# Reduce the downloaded botanical reference to a practical scene asset.
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(ROOT / "assets/vegetation/tree_small_02/tree_small_02.gltf"))
for obj in list(bpy.context.scene.objects):
    if obj.type != "MESH":
        continue
    if len(obj.data.polygons) > 200000:
        mod = obj.modifiers.new("Game mesh reduction", "DECIMATE")
        mod.ratio = min(1.0, 200000 / len(obj.data.polygons))
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.ops.export_scene.gltf(filepath=str(OUTPUT / "field_tree.glb"), export_format="GLB", export_apply=True)
print("TREE_EXPORT_OK")
