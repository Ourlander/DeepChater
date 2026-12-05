extends Control
const Session = preload("res://simulation/session.gd")
var session = Session.new()
var clock = session.clock
var world = session.world
var display: RichTextLabel
var status: Label
var save_path: String = Session.SAVE_PATH
func _ready() -> void:
	var root := VBoxContainer.new()
	add_child(root)
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var heading := Label.new()
	heading.text = "文艺复兴：鲜活欧洲 | 活着的村庄 V0.0.3"
	heading.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	heading.add_theme_font_size_override("font_size", 25)
	root.add_child(heading)
	var bar := HFlowContainer.new()
	root.add_child(bar)
	for s in [0, 1, 5, 20, 100]:
		add_button(bar, "暂停" if s == 0 else str(s) + "倍", func(): clock.set_speed(s))
	add_button(bar, "推进1小时", func():
		for i in range(60): clock.step()
	)
	add_button(bar, "购买面包", func(): world.record(world.perform(world.PLAYER_ID, "buy_bread").message))
	add_button(bar, "吃面包", func(): world.record(world.perform(world.PLAYER_ID, "eat_bread").message))
	add_button(bar, "工作", func():
		world.current_minute = clock.total_minutes
		world.record(world.perform(world.PLAYER_ID, "work").message)
	)
	add_button(bar, "切换歉收", func():
		world.crisis = not world.crisis
		world.record("歉收状态：" + str(world.crisis))
	)
	add_button(bar, "保存", func():
		var error: Error = session.save_game(save_path)
		status.text = "已保存" if error == OK else "保存失败：" + error_string(error)
	)
	add_button(bar, "读取", func():
		var error: Error = session.load_game(save_path)
		status.text = "已读取" if error == OK else "读取失败：" + error_string(error)
	)
	status = Label.new()
	root.add_child(status)
	display = RichTextLabel.new()
	display.size_flags_vertical = Control.SIZE_EXPAND_FILL
	root.add_child(display)
func add_button(parent: Control, label: String, action: Callable) -> void:
	var b := Button.new()
	b.text = label
	b.pressed.connect(action)
	parent.add_child(b)
func _process(delta: float) -> void:
	clock.advance(delta)
	var lines: Array[String] = [clock.text(), "速度：%s | 粮食：%d | 市场面包：%d | 单价：%d | 市场资金：%d | 歉收：%s" % [clock.speed, world.grain, world.bread, world.price(), world.treasury, world.crisis], "", "居民 / 职业 / 钱币 / 面包 / 饥饿 / 疲劳"]
	lines.insert(2, "村庄供应：" + world.food_status())
	for p in world.people:
		lines.append("%s / %s / %d / %d / %d / %d" % [p.name,p.job,p.money,p.bread,p.hunger,p.fatigue])
	lines.append("\n世界事件日志")
	lines.append_array(world.log)
	display.text = "\n".join(lines)
