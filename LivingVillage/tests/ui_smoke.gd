extends SceneTree

var failures := 0

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var scene = load("res://main.tscn").instantiate()
	scene.save_path = "user://ui-smoke-save.json"
	root.add_child(scene)
	await process_frame
	scene.clock.set_speed(0)
	var buttons: Array[Node] = scene.find_children("*", "Button", true, false)
	var expected := ["购买面包", "吃面包", "工作", "保存", "读取"]
	var initial_bread: int = scene.world.person_by_id("p5").bread
	for label in expected:
		var found := false
		for button in buttons:
			if button.text == label:
				button.pressed.emit()
				found = true
				break
		if not found:
			failures += 1
			push_error("Missing button: " + label)
	if scene.world.person_by_id("p5").bread != initial_bread or scene.status.text != "已读取":
		failures += 1
		push_error("UI action or save/load failed")
	if not "p5" in scene.world.pending_workers:
		failures += 1
		push_error("Player work button failed")
	await process_frame
	await RenderingServer.frame_post_draw
	var path := "user://ui-smoke.png"
	root.get_texture().get_image().save_png(path)
	DirAccess.remove_absolute(ProjectSettings.globalize_path(scene.save_path))
	print("UI failures: %d; screenshot: %s" % [failures, ProjectSettings.globalize_path(path)])
	quit(0 if failures == 0 else 1)
