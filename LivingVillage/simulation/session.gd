extends RefCounted

const Clock = preload("res://simulation/world_clock.gd")
const World = preload("res://simulation/world.gd")
const Exploration = preload("res://game/exploration_state.gd")
const SAVE_VERSION := 2
const LEGACY_VERSIONS := [1]
const SAVE_PATH := "user://village.json"

var clock = Clock.new()
var world = World.new()
var exploration: Dictionary = Exploration.initial()

func _init() -> void:
	clock.minute_changed.connect(world.tick)

func snapshot() -> Dictionary:
	return {
		"version": SAVE_VERSION,
		"exploration": exploration.duplicate(true),
		"clock": {
			"minutes": clock.total_minutes,
			"speed": clock.speed,
			"accumulator": clock.accumulator,
		},
		"world": {
			"people": world.people.duplicate(true),
			"grain": world.grain,
			"bread": world.bread,
			"treasury": world.treasury,
			"crisis": world.crisis,
			"log": world.log.duplicate(),
			"work_days": world.work_days.duplicate(),
			"pending_workers": world.pending_workers.duplicate(),
		},
	}

func valid_integer(value: Variant, maximum: int = 1000000000) -> bool:
	if not (value is int or value is float):
		return false
	return is_finite(float(value)) and value >= 0 and value <= maximum and float(value) == floor(float(value))

func supported_version(value: Variant) -> bool:
	return value == SAVE_VERSION or value in LEGACY_VERSIONS

func validate(data: Variant) -> bool:
	if not data is Dictionary or not supported_version(data.get("version")):
		return false
	var c: Variant = data.get("clock")
	var w: Variant = data.get("world")
	if not c is Dictionary or not w is Dictionary:
		return false
	if not valid_integer(c.get("minutes")) or not valid_integer(c.get("speed"), 100):
		return false
	if not float(c.speed) in [0.0, 1.0, 5.0, 20.0, 100.0]:
		return false
	var remainder: Variant = c.get("accumulator")
	if not (remainder is float or remainder is int):
		return false
	if not is_finite(float(remainder)) or remainder < 0 or remainder >= 1:
		return false
	# Exploration is validated after the clock so harvest days can be bounded by
	# the saved time; legacy layouts are normalised before the check.
	if not Exploration.valid(Exploration.normalized(data.get("exploration", Exploration.initial())), int(c.minutes) / 1440):
		return false
	for key in ["grain", "bread", "treasury"]:
		if not valid_integer(w.get(key)):
			return false
	if not w.get("crisis") is bool or not w.get("log") is Array:
		return false
	if w.log.size() > 30:
		return false
	for message in w.log:
		if not message is String or message.length() > 2000:
			return false
	if not w.get("people") is Array or w.people.size() != world.people.size():
		return false
	var ids: Array = []
	for person in w.people:
		if not person is Dictionary:
			return false
		if not person.get("id") is String or person.id in ids or world.person_by_id(person.id).is_empty():
			return false
		ids.append(person.id)
		for key in ["name", "job"]:
			if not person.get(key) is String or person[key].length() > 100:
				return false
		for key in ["money", "bread", "hunger", "fatigue"]:
			if not valid_integer(person.get(key), 100 if key in ["hunger", "fatigue"] else 1000000000):
				return false
	var days: Variant = w.get("work_days", {})
	var pending: Variant = w.get("pending_workers", [])
	if not days is Dictionary or not pending is Array:
		return false
	for person_id in days:
		if not person_id is String or not person_id in ids or not valid_integer(days[person_id], int(c.minutes) / 1440):
			return false
	var seen: Array = []
	for person_id in pending:
		if not person_id is String or not person_id in ids or person_id in seen or not days.has(person_id):
			return false
		seen.append(person_id)
	return true

func restore(data: Variant) -> bool:
	# Validate the complete snapshot before touching the live simulation.
	if not validate(data):
		return false
	exploration = Exploration.normalized(data.get("exploration", Exploration.initial()))
	clock.total_minutes = int(data.clock.minutes)
	clock.set_speed(float(data.clock.speed))
	clock.accumulator = float(data.clock.accumulator)
	world.people = data.world.people.duplicate(true)
	for person in world.people:
		for key in ["money", "bread", "hunger", "fatigue"]:
			person[key] = int(person[key])
	world.grain = int(data.world.grain)
	world.bread = int(data.world.bread)
	world.treasury = int(data.world.treasury)
	world.crisis = data.world.crisis
	world.log.assign(data.world.log)
	world.current_minute = clock.total_minutes
	world.work_days = data.world.get("work_days", {}).duplicate(true)
	for person_id in world.work_days:
		world.work_days[person_id] = int(world.work_days[person_id])
	world.pending_workers.assign(data.world.get("pending_workers", []))
	return true

func save_game(path: String = SAVE_PATH) -> Error:
	var temporary := path + ".tmp"
	var file := FileAccess.open(temporary, FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	file.store_string(JSON.stringify(snapshot(), "", true, true))
	file.flush()
	var error := file.get_error()
	file.close()
	if error != OK:
		return error
	return DirAccess.rename_absolute(ProjectSettings.globalize_path(temporary), ProjectSettings.globalize_path(path))

func load_game(path: String = SAVE_PATH) -> Error:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return FileAccess.get_open_error()
	if file.get_length() > 1000000:
		file.close()
		return ERR_FILE_CORRUPT
	var text := file.get_as_text()
	file.close()
	var parser := JSON.new()
	if parser.parse(text) != OK:
		return ERR_FILE_CORRUPT
	return OK if restore(parser.data) else ERR_FILE_CORRUPT
