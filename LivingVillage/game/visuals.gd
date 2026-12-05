extends RefCounted

static func material(color: Color) -> StandardMaterial3D:
	var result := StandardMaterial3D.new()
	result.albedo_color = color
	result.roughness = 0.95
	return result

static func mesh(parent: Node3D, shape: Mesh, at: Vector3, color: Color) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	instance.mesh = shape
	instance.material_override = material(color)
	instance.position = at
	parent.add_child(instance)
	return instance

static func box(parent: Node3D, size: Vector3, at: Vector3, color: Color, solid: bool = false) -> MeshInstance3D:
	var shape := BoxMesh.new()
	shape.size = size
	var instance := mesh(parent, shape, at, color)
	if solid:
		var body := StaticBody3D.new()
		var collision := CollisionShape3D.new()
		var bounds := BoxShape3D.new()
		bounds.size = size
		collision.shape = bounds
		body.position = at
		body.add_child(collision)
		parent.add_child(body)
	return instance

static func cylinder(parent: Node3D, bottom: float, top: float, height: float, at: Vector3, color: Color) -> MeshInstance3D:
	var shape := CylinderMesh.new()
	shape.bottom_radius = bottom
	shape.top_radius = top
	shape.height = height
	shape.radial_segments = 7
	return mesh(parent, shape, at, color)

static func person(parent: Node3D, color: Color) -> Node3D:
	var figure := Node3D.new()
	parent.add_child(figure)
	cylinder(figure, 0.3, 0.23, 0.66, Vector3(0, 1.05, 0), color)
	var head := SphereMesh.new()
	head.radius = 0.2
	head.height = 0.4
	head.radial_segments = 10
	head.rings = 5
	mesh(figure, head, Vector3(0, 1.61, 0), Color("#d8b093"))
	cylinder(figure, 0.25, 0.23, 0.12, Vector3(0, 1.79, 0), color.darkened(0.3))
	for side in [-1, 1]:
		var leg := box(figure, Vector3(0.17, 0.65, 0.2), Vector3(side * 0.14, 0.36, 0), Color("#42453e"))
		leg.name = "LeftLeg" if side == -1 else "RightLeg"
		box(figure, Vector3(0.17, 0.57, 0.18), Vector3(side * 0.34, 1.05, 0), color.darkened(0.15))
		box(figure, Vector3(0.19, 0.12, 0.34), Vector3(side * 0.14, 0.07, -0.06), Color("#30332f"))
	return figure
