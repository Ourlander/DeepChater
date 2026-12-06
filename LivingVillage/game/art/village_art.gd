extends RefCounted

const V = preload("res://game/visuals.gd")
const COTTAGE := "res://assets/models/tuscan_cottage.glb"
const TREE := "res://assets/models/field_tree.glb"
static var materials: Dictionary = {}

static func surface(id: String, scale: float = 1.0) -> StandardMaterial3D:
	var key := id + str(scale)
	if materials.has(key):
		return materials[key]
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = load("res://assets/textures/%s/albedo.jpg" % id)
	mat.normal_enabled = true
	mat.normal_texture = load("res://assets/textures/%s/normal.jpg" % id)
	mat.normal_scale = 0.7
	mat.roughness_texture = load("res://assets/textures/%s/roughness.jpg" % id)
	mat.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	mat.roughness = 0.95
	mat.uv1_triplanar = true
	mat.uv1_scale = Vector3.ONE * scale
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	materials[key] = mat
	return mat

static func lighting(parent: Node3D) -> void:
	var environment := WorldEnvironment.new()
	environment.name = "VillageAtmosphere"
	var settings := Environment.new()
	var sky := Sky.new()
	var atmosphere := ProceduralSkyMaterial.new()
	atmosphere.sky_top_color = Color("#4e8cb1")
	atmosphere.sky_horizon_color = Color("#d7e1df")
	atmosphere.ground_bottom_color = Color("#4d584d")
	atmosphere.ground_horizon_color = Color("#bfc9bc")
	atmosphere.sky_curve = 0.18
	sky.sky_material = atmosphere
	settings.sky = sky
	settings.background_mode = Environment.BG_SKY
	settings.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	settings.ambient_light_energy = 0.35
	settings.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	settings.fog_enabled = true
	settings.fog_light_color = Color("#becdcc")
	settings.fog_density = 0.0018
	environment.environment = settings
	parent.add_child(environment)
	var sun := DirectionalLight3D.new()
	sun.name = "AfternoonSun"
	sun.rotation_degrees = Vector3(-42, -38, 0)
	sun.light_color = Color("#fff1d9")
	sun.light_energy = 0.8
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 110
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.shadow_bias = 0.025
	parent.add_child(sun)

static func height(x: float, z: float) -> float:
	var edge := smoothstep(36.0, 100.0, maxf(absf(x), absf(z)))
	return edge * (3.8 + sin(x * 0.046) * 2.8 + cos(z * 0.063) * 2.2)

static func terrain(parent: Node3D) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for z in range(-150, 150, 3):
		for x in range(-150, 150, 3):
			for point in [Vector2(x, z), Vector2(x + 3, z), Vector2(x, z + 3), Vector2(x + 3, z), Vector2(x + 3, z + 3), Vector2(x, z + 3)]:
				st.set_uv(point / 4)
				st.add_vertex(Vector3(point.x, height(point.x, point.y), point.y))
	st.generate_normals()
	var mesh := MeshInstance3D.new()
	mesh.name = "RollingGround"
	mesh.mesh = st.commit()
	mesh.material_override = surface("aerial_grass_rock", 0.3)
	parent.add_child(mesh)
	mesh.create_trimesh_collision()
	path(parent, Vector3(0, 0, -57), Vector3(0, 0, 57), 5.5)
	path(parent, Vector3(-42, 0, -15), Vector3(25, 0, -15), 3.0)
	path(parent, Vector3(-10, 0, -2.2), Vector3(0, 0, 0), 1.6)
	var square := V.box(parent, Vector3(13, 0.025, 10), Vector3(-2, 0.025, -0.6), Color.WHITE)
	square.material_override = surface("cobblestone_floor_02", 0.45)

static func path(parent: Node3D, start: Vector3, end: Vector3, width: float) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var direction := (end - start).normalized()
	var side := Vector3(-direction.z, 0, direction.x)
	var count := int(start.distance_to(end) / 1.8)
	for i in range(count):
		var center_a := start.lerp(end, float(i) / count)
		var center_b := start.lerp(end, float(i + 1) / count)
		var a_width := width * (0.5 + sin(i * 1.7) * 0.06)
		var b_width := width * (0.5 + sin((i + 1) * 1.7) * 0.06)
		for point in [center_a - side * a_width, center_b - side * b_width, center_a + side * a_width,
			center_a + side * a_width, center_b - side * b_width, center_b + side * b_width]:
			st.set_uv(Vector2(point.x, point.z) * 0.32)
			st.add_vertex(point + Vector3.UP * 0.045)
	st.generate_normals()
	var instance := MeshInstance3D.new()
	instance.mesh = st.commit()
	instance.material_override = surface("cobblestone_floor_02", 0.4)
	parent.add_child(instance)

static func collision(parent: Node3D, at: Vector3, size: Vector3) -> void:
	var body := StaticBody3D.new()
	body.position = at
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	body.add_child(shape)
	parent.add_child(body)

static func house(parent: Node3D, at: Vector3, enterable: bool = false) -> void:
	var root := Node3D.new()
	root.name = "Cottage" if enterable else "VillageHouse"
	root.position = at
	parent.add_child(root)
	var model: Node3D = load(COTTAGE).instantiate()
	model.name = "CottageModel"
	root.add_child(model)
	apply_model_materials(model)
	# The export faces +Z in Godot. Match collisions to actual wall sections.
	collision(root, Vector3(-2.6, 1.7, 0), Vector3(0.3, 3.4, 4.7))
	collision(root, Vector3(2.6, 1.7, 0), Vector3(0.3, 3.4, 4.7))
	collision(root, Vector3(0, 1.7, -2.35), Vector3(5.5, 3.4, 0.3))
	for side in [-1, 1]:
		collision(root, Vector3(side * 1.68, 1.7, 2.35), Vector3(2.14, 3.4, 0.3))
	collision(root, Vector3(0, 2.84, 2.35), Vector3(1.23, 1.12, 0.3))
	if not enterable:
		collision(root, Vector3(0, 1.05, 2.35), Vector3(1.2, 2.1, 0.3))
	else:
		collision(root, Vector3(-1.55, 0.35, 0.1), Vector3(1.1, 0.7, 1.9))
		collision(root, Vector3(1.45, 0.45, -0.75), Vector3(1.5, 0.9, 0.8))
		var light := OmniLight3D.new()
		light.position = Vector3(0, 2.7, 0)
		light.light_color = Color("#e4d9bf")
		light.light_energy = 0.3
		light.omni_range = 4
		root.add_child(light)

static func apply_model_materials(node: Node) -> void:
	if node is MeshInstance3D:
		for i in range(node.mesh.get_surface_count()):
			var mat: Material = node.mesh.surface_get_material(i)
			if mat == null:
				continue
			if mat.resource_name.begins_with("Weathered"):
				node.set_surface_override_material(i, surface("plastered_stone_wall", 0.6))
			elif mat.resource_name.begins_with("Aged"):
				node.set_surface_override_material(i, surface("medieval_wood", 0.8))
			elif mat.resource_name.begins_with("Cut"):
				var limestone := surface("plastered_stone_wall", 1.3).duplicate() as StandardMaterial3D
				limestone.albedo_color = Color("#c1bfb1")
				node.set_surface_override_material(i, limestone)
	for child in node.get_children():
		apply_model_materials(child)

static func trees(parent: Node3D) -> void:
	var packed: PackedScene = load(TREE)
	var rng := RandomNumberGenerator.new()
	rng.seed = 1450
	for i in range(44):
		var at := Vector3(rng.randf_range(-48, -14), 0, rng.randf_range(-40, 18))
		if at.distance_to(Vector3(-24, 0, -18)) < 4:
			continue
		var tree := packed.instantiate() as Node3D
		tree.name = "FieldTree"
		tree.set_meta("field_tree", true)
		tree.position = at + Vector3.DOWN * 0.08
		tree.rotation.y = rng.randf_range(-PI, PI)
		tree.scale = Vector3.ONE * rng.randf_range(0.75, 1.18)
		parent.add_child(tree)
		var trunk := StaticBody3D.new()
		var collider := CollisionShape3D.new()
		var bounds := CylinderShape3D.new()
		bounds.radius = 0.25
		bounds.height = 2.5
		collider.shape = bounds
		trunk.position = at + Vector3.UP * 1.25
		trunk.add_child(collider)
		parent.add_child(trunk)

static func details(parent: Node3D) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 2215
	var grass := MultiMesh.new()
	var blade := ArrayMesh.new()
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for angle in [0.0, 1.05, 2.1]:
		var d := Vector3(cos(angle), 0, sin(angle)) * 0.13
		for p in [-d, Vector3(0.08, 0.55, 0.02), d]:
			st.set_uv(Vector2(0.5, p.y / 0.55))
			st.add_vertex(p)
	st.generate_normals()
	blade = st.commit()
	var mat := ShaderMaterial.new()
	mat.shader = load("res://game/art/grass.gdshader")
	blade.surface_set_material(0, mat)
	grass.transform_format = MultiMesh.TRANSFORM_3D
	grass.use_colors = true
	grass.mesh = blade
	grass.instance_count = 6000
	var used := 0
	for i in range(9000):
		if used >= grass.instance_count:
			break
		var x := rng.randf_range(-58, 58)
		var z := rng.randf_range(-58, 58)
		if absf(x) < 4 or absf(z + 15) < 2.5 or (x > -15 and x < 14 and z > -36 and z < 8):
			continue
		var transform := Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.3, 1.2)), Vector3(x, height(x, z), z))
		grass.set_instance_transform(used, transform)
		grass.set_instance_color(used, Color(0.7 + rng.randf() * 0.3, 0.8 + rng.randf() * 0.2, 0.7))
		used += 1
	grass.visible_instance_count = used
	var instance := MultiMeshInstance3D.new()
	instance.name = "GrassTufts"
	instance.multimesh = grass
	parent.add_child(instance)
	for i in range(45):
		var at := Vector3(rng.randf_range(-45, -17), 0.08, rng.randf_range(-37, 14))
		var rock := SphereMesh.new()
		rock.radial_segments = 9
		rock.rings = 5
		rock.radius = rng.randf_range(0.15, 0.45)
		rock.height = rock.radius * 1.1
		var item := V.mesh(parent, rock, at, Color("#858d80"))
		item.scale = Vector3(1.5, 0.7, 1)
		item.rotation.y = rng.randf() * TAU
	# Keep the field open; crops and rails add scale without blocking travel.
	for i in range(10):
		var row := V.box(parent, Vector3(0.45, 0.04, 14), Vector3(11 + i * 1.2, 0.025, -13), Color("#555645"))
		row.material_override = surface("aerial_grass_rock", 0.8)
	for z in [-21.5, -5.0]:
		for x in [11, 14, 17, 20, 23]:
			V.box(parent, Vector3(0.12, 1.0, 0.12), Vector3(x, 0.5, z), Color("#626955"))
		for y in [0.4, 0.8]:
			V.box(parent, Vector3(12, 0.08, 0.08), Vector3(17, y, z), Color("#777965"))

static func build(parent: Node3D) -> void:
	var root := Node3D.new()
	root.name = "VillageArt"
	parent.add_child(root)
	lighting(root)
	terrain(root)
	house(root, Vector3(-10, 0, -5), true)
	house(root, Vector3(9, 0, -1))
	house(root, Vector3(10, 0, -25))
	house(root, Vector3(-10, 0, -30))
	trees(root)
	details(root)
	var stall := V.box(root, Vector3(2.5, 0.85, 0.8), Vector3(-4, 0.425, -1.3), Color.WHITE, true)
	stall.material_override = surface("medieval_wood", 0.6)
	for side in [-1, 1]:
		V.box(root, Vector3(0.09, 2.4, 0.09), Vector3(-4 + side * 1.3, 1.2, -1.6), Color("#5b6357"))
	var canopy := V.box(root, Vector3(3, 0.06, 2), Vector3(-4, 2.3, -1.3), Color("#7e7278"))
	canopy.rotation.x = 0.09
