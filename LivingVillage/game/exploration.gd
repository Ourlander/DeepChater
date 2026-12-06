extends Node3D

const Session = preload("res://simulation/session.gd")
const State = preload("res://game/exploration_state.gd")
const Player = preload("res://game/player.gd")
const Visuals = preload("res://game/visuals.gd")
const Activities = preload("res://game/activities.gd")
const VillageArt = preload("res://game/art/village_art.gd")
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
var bedding: Node3D
var last_day := -1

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
	VillageArt.build(self)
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
			"workbench":
				Visuals.box(target, Vector3(1.8, 0.16, 0.8), Vector3(0, 0.9, 0), Color("#858578"), true)
				for side in [-1, 1]:
					Visuals.box(target, Vector3(0.15, 0.85, 0.65), Vector3(side * 0.65, 0.425, 0), Color("#626553"))
				Visuals.box(target, Vector3(0.4, 0.08, 0.22), Vector3(0.3, 1.02, 0), Color("#b4b7ad"))
			"camp":
				for i in range(9):
					var angle := i * TAU / 9
					Visuals.box(target, Vector3(0.27, 0.18, 0.27), Vector3(cos(angle) * 0.55, 0.09, sin(angle) * 0.55), Color("#9ca39b"))
		if entry.kind in ["merchant", "farmer", "workbench", "camp"]:
			var label := Label3D.new()
			label.text = entry.name
			label.font_size = 36
			label.pixel_size = 0.008
			label.position.y = 2.2
			label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			target.add_child(label)
	bedding = Node3D.new()
	bedding.name = "Bedding"
	add_child(bedding)
	Visuals.box(bedding, Vector3(0.8, 0.13, 1.8), Vector3(0, 0.1, 0), Color("#a4ad93"))
	Visuals.cylinder(bedding, 0.2, 0.2, 0.8, Vector3(0, 0.23, -0.7), Color("#697c78")).rotation.z = PI / 2
	player = Player.new()
	add_child(player)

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
		"workbench":
			active_target = id
			open_panel("公共工作台", "台边备有旧布与绑绳，可自由取用。\n在工作台边制作能省下两分钟，但手工活不必非得在这里做。\n木料 %d · 铺盖 %d\n手艺经验 %d" % [
				session.exploration.wood, session.exploration.bedrolls, session.exploration.craft_xp])
			button("制作简易铺盖 · 木料 1 · %d 分钟" % Activities.craft_minutes(session.exploration, true),
				func(): run_activity("craft_bedroll", {"at_workbench": true}))
			button("离开", close_panel)
		"camp":
			active_target = id
			open_panel("旧路营地", "石圈是旧日旅人留下的歇脚处。\n这里可以扎营；不过铺盖随处都能铺开，也随时能收起。\n疲劳 %d / 100" % session.world.person_by_id("p5").fatigue)
			button("继续赶路", close_panel)
		"wood":
			# Branches regrow with the world day, so finishing the map does not
			# leave the woods permanently empty.
			if int(session.exploration.harvested.get(id, -1)) == today():
				return false
			session.exploration.harvested[id] = today()
			session.exploration.harvests = int(session.exploration.harvests) + 1
			session.exploration.wood = int(session.exploration.wood) + 1
			targets[id].hide()
			message("获得：" + entry.name)
		"bread":
			if id in session.exploration.collected:
				return false
			session.exploration.collected.append(id)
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

func run_activity(action: String, context: Dictionary = {}) -> bool:
	var payload := context.duplicate(true)
	if action == "place_bedroll" and not payload.has("position"):
		payload["position"] = player.global_position
	if action in ["rest", "place_bedroll", "pack_bedroll"] and not player.is_on_floor():
		message("站稳之后再做这件事")
		return false
	var result := Activities.perform(session, action, payload)
	refresh_targets()
	if panel.visible:
		if active_target.is_empty() or not targets.has(active_target):
			inventory()
		else:
			interact(active_target)
	message(result.message)
	return result.ok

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
	active_target = ""
	var camp: Array = session.exploration.camp_pos
	open_panel("随身物品", "钱币  %d\n面包  %d\n木料  %d\n简易铺盖  %d\n手艺经验  %d\n疲劳  %d / 100\n\n木料委托：%s\n扎营：%s" % [
		person.money, person.bread, session.exploration.wood,
		session.exploration.bedrolls, session.exploration.craft_xp, person.fatigue,
		{"available": "未接受", "accepted": "进行中", "completed": "已完成"}[session.exploration.quest],
		"铺盖已展开" if camp.size() == 3 else "未扎营"])
	button("制作铺盖 · 木料 1 · %d 分钟" % Activities.craft_minutes(session.exploration, false),
		func(): run_activity("craft_bedroll"))
	if camp.size() == 3:
		button("休息一小时 · 恢复 %d" % Activities.rest_relief(session.exploration),
			func(): run_activity("rest"))
		button("收起铺盖 · %d 分钟" % Activities.PACK_MINUTES, func(): run_activity("pack_bedroll"))
	else:
		button("就地铺开铺盖 · %d 分钟" % Activities.PLACE_MINUTES, func(): run_activity("place_bedroll"))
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
	last_day = -1
	refresh_targets()

func today() -> int:
	return session.clock.total_minutes / 1440

func refresh_targets() -> void:
	var day := today()
	for id in targets:
		var entry: Dictionary = targets[id].get_meta("data")
		match entry.kind:
			"wood":
				targets[id].visible = int(session.exploration.harvested.get(id, -1)) != day
			"bread":
				targets[id].visible = not id in session.exploration.collected
			_:
				targets[id].visible = true
	last_day = day
	var camp: Array = session.exploration.camp_pos
	bedding.visible = camp.size() == 3
	if bedding.visible:
		bedding.position = Vector3(camp[0], camp[1], camp[2])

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
	if today() != last_day:
		refresh_targets()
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
