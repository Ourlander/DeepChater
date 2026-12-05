extends SceneTree

const Scene = preload("res://game/exploration.tscn")
var checks := 0
var failures := 0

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

func run() -> void:
	var game = Scene.instantiate()
	game.test_mode = true
	game.save_path = "user://exploration-test.json"
	root.add_child(game)
	game.session.clock.set_speed(0)
	await frames(10)
	check(game.player.is_on_floor(), "Player settles on ground")
	check(not game.interact("merchant"), "Distant interaction rejected")
	var initial: Vector3 = game.player.position
	game.player.move_override = Vector2(1, 0)
	await frames(30)
	game.player.move_override = Vector2.ZERO
	await frames(5)
	check(game.player.position.x > initial.x + 0.5, "Physics movement")
	var walking_distance: float = game.player.position.x - initial.x
	game.player.position = initial
	game.player.velocity = Vector3.ZERO
	Input.action_press("sprint")
	game.player.move_override = Vector2(1, 0)
	await frames(30)
	Input.action_release("sprint")
	game.player.move_override = Vector2.ZERO
	await frames(5)
	check(game.player.position.x - initial.x > walking_distance * 1.4, "Sprint faster than walking")
	game.player.rotate_camera(Vector2(100, 10000))
	check(game.player.arm.rotation.x >= -0.9, "Camera pitch clamped")
	check(absf(game.player.pivot.rotation.y) > 0.1, "Camera yaw responds")
	game.player.position = Vector3(9, 0.02, 4.5)
	game.player.pivot.rotation.y = 0
	game.player.move_override = Vector2(0, -1)
	await frames(90)
	game.player.move_override = Vector2.ZERO
	check(game.player.position.z > 1.7, "Building collision prevents passage")
	game.player.position = Vector3(9, 0.02, -5)
	game.player.pivot.rotation.y = 0
	await frames(8)
	check(game.player.arm.get_hit_length() < game.player.arm.spring_length, "Camera retracts before building")
	game.player.position = Vector3(0, 0.02, 7)
	await frames(8)
	Input.action_press("jump")
	await frames(3)
	Input.action_release("jump")
	check(game.player.position.y > 0.1, "Jump leaves ground")
	await frames(75)
	check(game.player.is_on_floor(), "Jump lands on ground")
	game.player.position = game.targets.merchant.position + Vector3(0, 0.05, 1.5)
	await frames(4)
	check(game.interact("merchant"), "Nearby merchant dialogue")
	var bread_before: int = game.session.world.person_by_id("p5").bread
	for child in game.panel_body.get_children():
		if child is Button and child.text.begins_with("买一份"):
			child.pressed.emit()
			break
	check(game.session.world.person_by_id("p5").bread == bread_before + 1, "Merchant button purchases bread")
	game.inventory()
	for child in game.panel_body.get_children():
		if child is Button and child.text == "吃一份面包":
			child.pressed.emit()
			break
	check(game.session.world.person_by_id("p5").bread == bread_before, "Inventory button consumes food")
	game.close_panel()
	for id in ["wood_01", "wood_02", "wood_03"]:
		game.player.position = game.targets[id].position + Vector3(0, 0.05, 1.4)
		await frames(3)
		check(game.interact(id), "Collect nearby " + id)
		check(not game.interact(id), "No repeated collection " + id)
	check(game.session.exploration.wood == 3, "Wood inventory")
	game.player.position = game.targets.farmer.position + Vector3(0, 0.05, 1.5)
	await frames(3)
	check(game.interact("farmer"), "Talk to farmer")
	check(game.session.exploration.quest == "available", "Talking does not force quest")
	game.close_panel()
	game.interact("farmer")
	for child in game.panel_body.get_children():
		if child is Button and child.text == "答应帮忙":
			child.pressed.emit()
			break
	check(game.session.exploration.quest == "accepted", "Quest accepted explicitly")
	var money: int = game.session.world.person_by_id("p5").money
	check(game.complete_quest().contains("六枚"), "Optional delivery")
	check(game.session.exploration.wood == 0 and game.session.world.person_by_id("p5").money == money + 6, "Delivery exchanges goods and money")
	check(game.complete_quest() == "无法交付", "Quest reward cannot repeat")
	game.player.position = game.targets.overlook.position + Vector3(0, 0.05, 1.5)
	await frames(3)
	check(game.interact("overlook"), "Discover optional landmark")
	check(game.session.exploration.discovered, "Discovery recorded")
	game.close_panel()
	check(game.save_progress() == OK, "Exploration save")
	var saved: Dictionary = game.session.snapshot()
	game.player.position = Vector3(0, 0.1, 7)
	game.session.exploration.wood = 99
	check(game.load_progress() == OK, "Exploration load")
	for i in range(3):
		check(is_equal_approx(game.session.exploration.position[i], saved.exploration.position[i]), "Position component round trip")
	# JSON preserves decimal precision, not the exact binary float at tiny heights.
	saved.exploration.position = game.session.exploration.position.duplicate()
	check(game.session.snapshot() == saved, "Full exploration state round trip")
	check(not game.targets.wood_01.visible, "Collected item stays absent after load")
	var invalid: Dictionary = saved.duplicate(true)
	invalid.exploration.position[0] = 10000
	check(not game.session.restore(invalid), "Out of bounds save rejected")
	invalid = saved.duplicate(true)
	invalid.exploration.wood = 4
	check(not game.session.restore(invalid), "Impossible collected inventory rejected")
	check(game.session.snapshot() == saved, "Invalid exploration save preserves state")
	var legacy: Dictionary = saved.duplicate(true)
	legacy.erase("exploration")
	check(game.session.restore(legacy), "Legacy save receives initial exploration state")
	game.apply_state()
	game.player.pivot.rotation.y = 0.45
	await frames(5)
	if DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		var image := root.get_texture().get_image()
		image.save_png("user://exploration-test.png")
		var a := image.get_pixel(image.get_width() / 2, image.get_height() / 2)
		var b := image.get_pixel(10, 10)
		check(a != b, "Rendered scene is not a flat frame")
		var brightness := 0.0
		for y in range(0, image.get_height(), 20):
			for x in range(0, image.get_width(), 20):
				brightness += image.get_pixel(x, y).get_luminance()
		check(brightness > 5, "Rendered pixels are nonblank")
		print("Screenshot: ", ProjectSettings.globalize_path("user://exploration-test.png"))
		root.size = Vector2i(800, 600)
		game.inventory()
		await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("user://exploration-compact.png")
		var logical_size := root.get_visible_rect().size
		check(game.panel.get_global_rect().end.x <= logical_size.x, "Compact panel fits horizontally")
		check(game.panel.get_global_rect().end.y <= logical_size.y, "Compact panel fits vertically")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(game.save_path))
	print("%d exploration checks, %d failures" % [checks, failures])
	quit(0 if failures == 0 else 1)
