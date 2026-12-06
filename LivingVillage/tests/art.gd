extends SceneTree

const Scene = preload("res://game/exploration.tscn")
var failures := 0
var checks := 0

func check(value: bool, label: String) -> void:
	checks += 1
	if not value:
		failures += 1
		push_error(label)

func frames(count: int) -> void:
	for i in range(count):
		await physics_frame

func _initialize() -> void:
	call_deferred("run")

func screenshot(path: String) -> void:
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	image.save_png("user://" + path)
	var dark := 0
	var light := 0
	for y in range(0, image.get_height(), 16):
		for x in range(0, image.get_width(), 16):
			var value := image.get_pixel(x, y).get_luminance()
			if value < 0.3:
				dark += 1
			if value > 0.4:
				light += 1
	check(dark > 10 and light > 10, "Rendered detail and lighting: " + path)

func run() -> void:
	var game = Scene.instantiate()
	game.test_mode = true
	root.add_child(game)
	game.session.clock.set_speed(0)
	await frames(10)
	check(game.player.is_on_floor(), "Ground collision")
	check(game.get_node_or_null("VillageArt/Cottage/CottageModel") != null, "Imported cottage")
	check(game.get_node("VillageArt/GrassTufts").multimesh.visible_instance_count > 1000, "Grass instancing")
	var trees := 0
	for child in game.get_node("VillageArt").get_children():
		if child.has_meta("field_tree"):
			trees += 1
	check(trees > 30, "Imported tree instances")
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.current = true
	camera.fov = 58
	camera.position = Vector3(3, 4.1, 13)
	camera.look_at(Vector3(-6, 1.6, -5))
	await frames(4)
	await screenshot("art-village.png")
	camera.position = Vector3(-5.8, 2.4, 1.4)
	camera.look_at(Vector3(-10, 2.2, -4.5))
	await frames(4)
	await screenshot("art-cottage.png")
	game.player.position = Vector3(-10, 0.05, -0.6)
	game.player.pivot.rotation.y = 0
	game.player.move_override = Vector2(0, -1)
	await frames(65)
	game.player.move_override = Vector2.ZERO
	check(game.player.position.z < -3.0, "Walk through sample cottage doorway")
	check(game.player.position.y > -0.2, "Interior ground supports player")
	game.player.figure.hide()
	camera.position = Vector3(-10, 1.7, -2.2)
	camera.look_at(Vector3(-10.5, 1.2, -6.4))
	await frames(4)
	await screenshot("art-interior.png")
	game.player.figure.show()
	camera.position = Vector3(-9, 2.4, 11)
	camera.look_at(Vector3(-27, 2.0, -18))
	await frames(4)
	await screenshot("art-woodland.png")
	var wind_before := root.get_texture().get_image()
	await frames(45)
	await RenderingServer.frame_post_draw
	var wind_after := root.get_texture().get_image()
	var changed := 0
	for y in range(200, wind_before.get_height(), 4):
		for x in range(0, wind_before.get_width(), 4):
			if wind_before.get_pixel(x, y) != wind_after.get_pixel(x, y):
				changed += 1
	check(changed > 10, "Vegetation wind changes rendered pixels")
	root.size = Vector2i(800, 600)
	camera.position = Vector3(3, 4.1, 13)
	camera.look_at(Vector3(-6, 1.6, -5))
	await frames(4)
	await screenshot("art-compact.png")
	print("%d art checks, %d failures; draw calls: %d" % [checks, failures, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)])
	quit(0 if failures == 0 else 1)
