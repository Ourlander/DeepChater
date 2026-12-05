extends CharacterBody3D

const Visuals = preload("res://game/visuals.gd")
var pivot: Node3D
var arm: SpringArm3D
var camera: Camera3D
var figure: Node3D
var enabled := true
var stride := 0.0
var move_override := Vector2.ZERO

func _ready() -> void:
	var collider := CollisionShape3D.new()
	var shape := CapsuleShape3D.new()
	shape.radius = 0.32
	shape.height = 1.8
	collider.shape = shape
	collider.position.y = 0.9
	add_child(collider)
	figure = Visuals.person(self, Color("#376866"))
	pivot = Node3D.new()
	pivot.position.y = 1.45
	add_child(pivot)
	arm = SpringArm3D.new()
	arm.spring_length = 5.6
	arm.margin = 0.22
	var camera_shape := SphereShape3D.new()
	camera_shape.radius = 0.22
	arm.shape = camera_shape
	arm.add_excluded_object(get_rid())
	pivot.add_child(arm)
	camera = Camera3D.new()
	camera.fov = 68
	camera.current = true
	arm.add_child(camera)
	arm.rotation.x = -0.22
	floor_snap_length = 0.25

func rotate_camera(movement: Vector2) -> void:
	pivot.rotation.y = wrapf(pivot.rotation.y - movement.x * 0.003, -PI, PI)
	arm.rotation.x = clampf(arm.rotation.x - movement.y * 0.003, -0.9, 0.35)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and enabled and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		rotate_camera(event.relative)

func _physics_process(delta: float) -> void:
	var direction := Vector2.ZERO
	if enabled:
		direction = Input.get_vector("move_left", "move_right", "move_forward", "move_back") + move_override
		direction = direction.limit_length()
	var world_direction := pivot.global_basis * Vector3(direction.x, 0, direction.y)
	world_direction.y = 0
	var speed := 6.5 if enabled and Input.is_action_pressed("sprint") else 3.4
	velocity.x = move_toward(velocity.x, world_direction.x * speed, delta * 24)
	velocity.z = move_toward(velocity.z, world_direction.z * speed, delta * 24)
	if not is_on_floor():
		velocity.y -= 20 * delta
	elif enabled and Input.is_action_just_pressed("jump"):
		velocity.y = 7
	move_and_slide()
	if Vector2(velocity.x, velocity.z).length() > 0.15:
		figure.rotation.y = lerp_angle(figure.rotation.y, atan2(-velocity.x, -velocity.z), delta * 12)
		stride += delta * speed * 2.5
	else:
		stride = 0
	figure.get_node("LeftLeg").rotation.x = sin(stride) * 0.4
	figure.get_node("RightLeg").rotation.x = -sin(stride) * 0.4
	position.x = clampf(position.x, -57, 57)
	position.z = clampf(position.z, -57, 57)
	if position.y < -5:
		position = Vector3(0, 0.1, 7)
		velocity = Vector3.ZERO
