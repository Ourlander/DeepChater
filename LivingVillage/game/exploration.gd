extends Node3D

const Session = preload("res://simulation/session.gd")
const State = preload("res://game/exploration_state.gd")
const Player = preload("res://game/player.gd")
const Visuals = preload("res://game/visuals.gd")
var session = Session.new()
var player: CharacterBody3D
var targets: Dictionary = {}
var hud: Label
var prompt: Label
var notice: Label
var panel: PanelContainer
var panel_body: VBoxContainer
var focus_id := ""
var active_target := ""
var save_path := "user://exploration.json"
var test_mode := false
var notice_seconds := 0.0

func _ready() -> void:
	setup_inputs()
	build_world()
	build_hud()
	apply_state()
	if not test_mode:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func setup_inputs() -> void:
	var mapping := {
		"move_forward": KEY_W, "move_back": KEY_S, "move_left": KEY_A, "move_right": KEY_D,
		"sprint": KEY_SHIFT, "jump": KEY_SPACE, "interact": KEY_E, "inventory": KEY_TAB,
		"save_game": KEY_F5, "load_game": KEY_F9,
	}
	for action in mapping:
		if not InputMap.has_action(action):
			InputMap.add_action(action)
		var key := InputEventKey.new()
		key.physical_keycode = mapping[action]
		if not InputMap.action_has_event(action, key):
			InputMap.action_add_event(action, key)

func build_world() -> void:
	var environment := WorldEnvironment.new()
	var settings := Environment.new()
	settings.background_mode = Environment.BG_COLOR
	settings.background_color = Color("#96bdcb")
	settings.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	settings.ambient_light_color = Color("#d7e2d5")
	settings.ambient_light_energy = 0.35
	settings.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	environment.environment = settings
	add_child(environment)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48, -30, 0)
	sun.light_color = Color("#fff4da")
	sun.light_energy = 0.8
	sun.shadow_enabled = true
	add_child(sun)
	Visuals.box(self, Vector3(120, 0.5, 120), Vector3(0, -0.25, 0), Color("#6d874e"), true)
	Visuals.box(self, Vector3(7, 0.04, 100), Vector3(0, 0.015, -5), Color("#aaa18b"))
	Visuals.box(self, Vector3(65, 0.05, 4), Vector3(-12, 0.025, -15), Color("#a6a08a"))
	Visuals.box(self, Vector3(15, 0.06, 13), Vector3(-3, 0.03, -1), Color("#b7b3a0"))
	build_house(Vector3(-10, 0, -5), Color("#d3d1bd"))
	build_house(Vector3(9, 0, -1), Color("#dad8c6"))
	build_house(Vector3(10, 0, -25), Color("#b9c2b6"))
	build_house(Vector3(-10, 0, -30), Color("#c6cbbd"))
	# Field rows and woods are distinct destinations, not a single corridor.
	Visuals.box(self, Vector3(16, 0.06, 16), Vector3(17, 0.03, -13), Color("#707149"))
	for i in range(10):
		Visuals.box(self, Vector3(0.3, 0.12, 15), Vector3(10.3 + i * 1.4, 0.12, -13), Color("#b2aa67"))
	var rng := RandomNumberGenerator.new()
	rng.seed = 1450
	for i in range(44):
		var at := Vector3(rng.randf_range(-48, -14), 0, rng.randf_range(-40, 18))
		if at.distance_to(Vector3(-24, 0, -18)) < 4:
			continue
		Visuals.cylinder(self, 0.28, 0.18, 2.5, at + Vector3.UP * 1.25, Color("#6b6751"))
		Visuals.cylinder(self, 1.7, 0.15, 3.3, at + Vector3.UP * 3.3, Color("#365c40"))
		var trunk := StaticBody3D.new()
		var collider := CollisionShape3D.new()
		var bounds := CylinderShape3D.new()
		bounds.radius = 0.25
		bounds.height = 2.5
		collider.shape = bounds
		trunk.position = at + Vector3.UP * 1.25
		trunk.add_child(collider)
		add_child(trunk)
	Visuals.box(self, Vector3(2.5, 0.85, 0.8), Vector3(-4, 0.425, -1.3), Color("#776c55"), true)
	Visuals.box(self, Vector3(3, 0.14, 2), Vector3(-4, 2.3, -1.3), Color("#784e55"))
	for entry in State.targets():
		var target := Node3D.new()
		target.name = entry.id
		target.position = Vector3(entry.position[0], entry.position[1], entry.position[2])
		target.set_meta("data", entry)
		add_child(target)
		targets[entry.id] = target
		match entry.kind:
			"merchant": Visuals.person(target, Color("#814c65"))
			"farmer": Visuals.person(target, Color("#8c8752"))
			"wood":
				var branch := Visuals.cylinder(target, 0.12, 0.1, 1.1, Vector3(0, 0.2, 0), Color("#645c49"))
				branch.rotation.z = PI / 2
			"bread":
				Visuals.box(target, Vector3(0.65, 0.15, 0.5), Vector3(0, 0.12, 0), Color("#c9a76c"))
			"discovery":
				Visuals.box(target, Vector3(0.65, 1.5, 0.45), Vector3(0, 0.75, 0), Color("#b8bdb2"), true)
		if entry.kind in ["merchant", "farmer"]:
			var label := Label3D.new()
			label.text = entry.name
			label.font_size = 36
			label.pixel_size = 0.008
			label.position.y = 2.2
			label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			target.add_child(label)
	player = Player.new()
	add_child(player)

func build_house(at: Vector3, wall: Color) -> void:
	var building := Node3D.new()
	building.position = at
	add_child(building)
	Visuals.box(building, Vector3(5.5, 3.4, 5), Vector3(0, 1.7, 0), wall, true)
	Visuals.box(building, Vector3(1.1, 2.1, 0.08), Vector3(0, 1.05, 2.54), Color("#565d55"))
	for side in [-1, 1]:
		Visuals.box(building, Vector3(0.8, 0.85, 0.08), Vector3(side * 1.7, 2.1, 2.55), Color("#526867"))
		var roof := Visuals.box(building, Vector3(3.5, 0.18, 5.8), Vector3(side * 1.4, 3.9, 0), Color("#a0675c"))
		roof.rotation.z = -side * 0.4

func build_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var margin := MarginContainer.new()
	margin.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	for side in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 18)
	margin.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(margin)
	var stack := VBoxContainer.new()
	margin.add_child(stack)
	hud = Label.new()
	hud.add_theme_font_size_override("font_size", 19)
	hud.add_theme_color_override("font_shadow_color", Color.BLACK)
	hud.add_theme_constant_override("shadow_outline_size", 4)
	stack.add_child(hud)
	notice = Label.new()
	notice.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	stack.add_child(notice)
	prompt = Label.new()
	prompt.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	prompt.position = Vector2(-200, -65)
	prompt.size = Vector2(400, 40)
	prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	prompt.add_theme_font_size_override("font_size", 21)
	prompt.add_theme_color_override("font_shadow_color", Color.BLACK)
	prompt.add_theme_constant_override("shadow_outline_size", 5)
	layer.add_child(prompt)
	panel = PanelContainer.new()
	panel.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	panel.position = Vector2(-210, -180)
	panel.custom_minimum_size = Vector2(420, 0)
	var style := StyleBoxFlat.new()
	style.bg_color = Color("#263b32")
	style.content_margin_left = 22
	style.content_margin_right = 22
	style.content_margin_top = 20
	style.content_margin_bottom = 20
	panel.add_theme_stylebox_override("panel", style)
	panel_body = VBoxContainer.new()
	panel_body.add_theme_constant_override("separation", 12)
	panel.add_child(panel_body)
	layer.add_child(panel)
	panel.hide()

func message(text: String) -> void:
	notice.text = text
	notice_seconds = 6

func open_panel(title: String, body: String) -> void:
	for child in panel_body.get_children():
		panel_body.remove_child(child)
		child.queue_free()
	var heading := Label.new()
	heading.text = title
	heading.add_theme_font_size_override("font_size", 23)
	panel_body.add_child(heading)
	var label := Label.new()
	label.text = body
	label.custom_minimum_size.x = 370
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	panel_body.add_child(label)
	panel.show()
	player.enabled = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

func button(text: String, action: Callable) -> void:
	var control := Button.new()
	control.text = text
	control.custom_minimum_size.y = 36
	control.pressed.connect(action)
	panel_body.add_child(control)

func close_panel() -> void:
	panel.hide()
	active_target = ""
	player.enabled = true
	if not test_mode:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func near_target(id: String) -> bool:
	if not targets.has(id) or not targets[id].visible:
		return false
	var target: Node3D = targets[id]
	if player.global_position.distance_to(target.global_position) > 2.6:
		return false
	var from := player.global_position + Vector3.UP * 1.2
	var to := target.global_position + Vector3.UP * 1.0
	var ray := PhysicsRayQueryParameters3D.create(from, to)
	ray.exclude = [player.get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(ray)
	return hit.is_empty() or target.is_ancestor_of(hit.collider)

func interact(id: String) -> bool:
	if not near_target(id):
		return false
	var entry: Dictionary = targets[id].get_meta("data")
	match entry.kind:
		"wood", "bread":
			if id in session.exploration.collected:
				return false
			session.exploration.collected.append(id)
			if entry.kind == "wood":
				session.exploration.wood += 1
			else:
				session.world.person_by_id("p5").bread += 1
			targets[id].hide()
			message("获得：" + entry.name)
		"discovery":
			session.exploration.discovered = true
			open_panel("旧路碑", "石碑上的刻痕指向山后的旧路。林间的空地曾是旅人的歇脚处。")
			button("离开", close_panel)
		"farmer":
			active_target = id
			open_panel("马可", "西边林地有些枯枝。你若愿意，可以带三份木料回来修补围栏。我付你六枚钱币；不着急，你也可以继续赶路。")
			match session.exploration.quest:
				"available":
					button("答应帮忙", func():
						session.exploration.quest = "accepted"
						close_panel()
						message("已接受：为马可收集三份木料")
					)
				"accepted":
					button("交付木料", func():
						message(complete_quest())
						close_panel()
					)
				"completed":
					var thanks := Label.new()
					thanks.text = "马可：多谢，这些木料正好够用。"
					panel_body.add_child(thanks)
			button("继续赶路", close_panel)
		"merchant":
			active_target = id
			open_panel("安娜", "面包在这里。听说西边旧路旁还能找到旅人留下的路碑。")
			button("买一份面包 · %d 钱币" % session.world.price(), func():
				if near_target("merchant"):
					message(session.world.perform("p5", "buy_bread").message)
				close_panel()
			)
			button("告别", close_panel)
	return true

func complete_quest() -> String:
	if not near_target("farmer") or session.exploration.quest != "accepted":
		return "无法交付"
	if session.exploration.wood < 3:
		return "木料不足三份"
	var farmer: Dictionary = session.world.person_by_id("p1")
	if farmer.money < 6:
		return "马可暂时没有足够的钱币"
	farmer.money -= 6
	session.world.person_by_id("p5").money += 6
	session.exploration.wood -= 3
	session.exploration.quest = "completed"
	return "马可收下木料，付给你六枚钱币"

func inventory() -> void:
	var person: Dictionary = session.world.person_by_id("p5")
	open_panel("随身物品", "钱币  %d\n面包  %d\n木料  %d\n\n木料委托：%s" % [
		person.money, person.bread, session.exploration.wood,
		{"available": "未接受", "accepted": "进行中", "completed": "已完成"}[session.exploration.quest]])
	button("吃一份面包", func():
		message(session.world.perform("p5", "eat_bread").message)
		inventory()
	)
	button("返回", close_panel)

func capture_state() -> void:
	session.exploration.position = [player.position.x, maxf(0, player.position.y), player.position.z]
	session.exploration.yaw = player.pivot.rotation.y
	session.exploration.pitch = player.arm.rotation.x

func apply_state() -> void:
	var state: Dictionary = session.exploration
	player.position = Vector3(state.position[0], state.position[1], state.position[2])
	player.velocity = Vector3.ZERO
	player.pivot.rotation.y = state.yaw
	player.arm.rotation.x = state.pitch
	for id in targets:
		targets[id].visible = not id in state.collected

func save_progress() -> Error:
	capture_state()
	return session.save_game(save_path)

func load_progress() -> Error:
	var error: Error = session.load_game(save_path)
	if error == OK:
		close_panel()
		apply_state()
		notice.text = ""
		notice_seconds = 0
	return error

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("inventory"):
		if panel.visible:
			close_panel()
		else:
			inventory()
	elif event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		if panel.visible:
			close_panel()
		else:
			open_panel("旅途", session.clock.text())
			button("保存进度", func(): message("已保存" if save_progress() == OK else "保存失败"))
			button("读取进度", func(): message("已读取" if load_progress() == OK else "读取失败"))
			button("继续", close_panel)
	elif event.is_action_pressed("interact") and not panel.visible:
		interact(focus_id)
	elif event.is_action_pressed("save_game"):
		message("已保存" if save_progress() == OK else "保存失败")
	elif event.is_action_pressed("load_game"):
		message("已读取" if load_progress() == OK else "读取失败")

func _process(delta: float) -> void:
	session.clock.advance(delta)
	var person: Dictionary = session.world.person_by_id("p5")
	hud.text = "托斯卡纳 · 村外旧路\n%s    钱币 %d    饥饿 %d" % [session.clock.text(), person.money, person.hunger]
	notice_seconds -= delta
	if notice_seconds <= 0:
		notice.text = ""
	focus_id = ""
	var best := 0.0
	for id in targets:
		if not near_target(id):
			continue
		var offset: Vector3 = targets[id].global_position - player.global_position
		var forward: Vector3 = -player.pivot.global_basis.z
		var score := forward.dot(offset.normalized())
		if score > best:
			best = score
			focus_id = id
	prompt.text = ""
	if not focus_id.is_empty() and not panel.visible:
		prompt.text = targets[focus_id].get_meta("data").name + "  [E]"

func _exit_tree() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
