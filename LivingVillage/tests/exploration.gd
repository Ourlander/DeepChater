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
		check(not game.interact(id), "No second harvest in the same day " + id)
	check(game.session.exploration.wood == 3, "Wood inventory")
	var day: int = game.today()
	game.session.clock.total_minutes += 1440
	await frames(3)
	check(game.today() == day + 1, "Day advances")
	check(game.targets.wood_01.visible, "Branches regrow with the new day")
	game.player.position = game.targets.wood_01.position + Vector3(0, 0.05, 1.4)
	await frames(3)
	check(game.interact("wood_01"), "Regrown branch can be harvested again")
	check(game.session.exploration.wood == 4, "Regrown wood counted")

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
	check(game.session.exploration.wood == 1 and game.session.world.person_by_id("p5").money == money + 6, "Delivery exchanges goods and money")
	check(game.complete_quest() == "无法交付", "Quest reward cannot repeat")
	game.player.position = game.targets.overlook.position + Vector3(0, 0.05, 1.5)
	await frames(3)
	check(game.interact("overlook"), "Discover optional landmark")
	check(game.session.exploration.discovered, "Discovery recorded")
	game.close_panel()

	# Freedom: basic crafting needs materials, not a station.
	game.player.position = Vector3(0, 0.05, 7)
	await frames(4)
	check(game.run_activity("craft_bedroll"), "Craft works away from the workbench")
	check(game.session.exploration.wood == 0 and game.session.exploration.bedrolls == 1, "Hand craft consumes wood")
	check(game.session.exploration.craft_xp == 10, "Craft grants practice")

	# Freedom: resting does not require bedding.
	game.session.world.person_by_id("p5").fatigue = 70
	var rest_start: int = game.session.clock.total_minutes
	check(game.run_activity("rest"), "Rest without bedding")
	check(game.session.clock.total_minutes == rest_start + 60, "Field rest advances time")
	var field_fatigue: int = game.session.world.person_by_id("p5").fatigue
	check(field_fatigue < 70, "Field rest recovers something")

	# Freedom: the camp can be pitched anywhere and packed up again.
	game.player.position = Vector3(4, 0.05, -6)
	await frames(4)
	check(game.run_activity("place_bedroll"), "Place bedding away from the old camp")
	check(game.session.exploration.camp_pos.size() == 3 and game.bedding.visible, "Bedding appears where placed")
	check(game.session.exploration.bedrolls == 0, "Placed bedding leaves inventory")
	game.session.world.person_by_id("p5").fatigue = 70
	check(game.run_activity("rest"), "Rest on bedding")
	check(70 - game.session.world.person_by_id("p5").fatigue > 70 - field_fatigue, "Bedding rest recovers more than field rest")
	check(game.run_activity("pack_bedroll"), "Pack bedding up")
	check(game.session.exploration.camp_pos.is_empty() and not game.bedding.visible, "Packing removes the camp")
	check(game.session.exploration.bedrolls == 1, "Packed bedding returns to inventory")

	# The workbench still shortens crafting, but is no longer a gate.
	game.player.position = game.targets.workbench.position + Vector3(0, 0.05, 1.5)
	await frames(3)
	check(game.interact("workbench"), "Workbench opens nearby")
	var crafted_before: int = game.session.exploration.crafted
	game.session.exploration.wood = int(game.session.exploration.wood) + 1
	game.session.exploration.harvests = int(game.session.exploration.harvests) + 1
	for child in game.panel_body.get_children():
		if child is Button and child.text.begins_with("制作简易"):
			child.pressed.emit()
			break
	check(game.session.exploration.crafted == crafted_before + 1, "Workbench button still crafts")
	game.close_panel()
	check(game.run_activity("place_bedroll"), "Camp can be pitched again before saving")
	game.player.pivot.rotation.y = 0.45
	game.player.arm.rotation.x = -0.45
	await frames(5)
	if DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("user://activities-test.png")
	check(game.save_progress() == OK, "Exploration save")
	var saved: Dictionary = game.session.snapshot()
	game.player.position = Vector3(0, 0.1, 7)
	game.session.exploration.wood = 99
	check(game.load_progress() == OK, "Exploration load")
	for i in range(3):
		check(is_equal_approx(game.session.exploration.position[i], saved.exploration.position[i]), "Position component round trip")
	# JSON preserves decimal precision, not the exact binary float at tiny heights.
	saved.exploration.position = game.session.exploration.position.duplicate()
	for i in range(saved.exploration.camp_pos.size()):
		check(is_equal_approx(game.session.exploration.camp_pos[i], saved.exploration.camp_pos[i]), "Camp position component round trip")
	saved.exploration.camp_pos = game.session.exploration.camp_pos.duplicate()
	check(game.session.snapshot() == saved, "Full exploration state round trip")
	# The branch was harvested on the current day, so it stays gone after loading.
	check(not game.targets.wood_01.visible, "Harvested branch stays gone for the day")
	check(game.bedding.visible, "Camp bedding restored after load")
	var invalid: Dictionary = saved.duplicate(true)
	invalid.exploration.position[0] = 10000
	check(not game.session.restore(invalid), "Out of bounds save rejected")
	invalid = saved.duplicate(true)
	invalid.exploration.wood = 50
	check(not game.session.restore(invalid), "Impossible inventory rejected")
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
		game.close_panel()
		game.player.position = game.targets.workbench.position + Vector3(0, 0.05, 1.5)
		await frames(3)
		game.interact("workbench")
		await process_frame
		check(game.panel.get_global_rect().end.x <= logical_size.x and game.panel.get_global_rect().end.y <= logical_size.y, "Compact workbench fits")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(game.save_path))
	print("%d exploration checks, %d failures" % [checks, failures])
	quit(0 if failures == 0 else 1)
