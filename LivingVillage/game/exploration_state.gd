extends RefCounted

const TARGETS_PATH := "res://data/exploration.json"

static func initial() -> Dictionary:
	return {
		"position": [0.0, 0.05, 7.0],
		"yaw": 0.0, "pitch": -0.22,
		"collected": [], "wood": 0,
		"quest": "available", "discovered": false,
	}

static func targets() -> Array:
	return JSON.parse_string(FileAccess.get_file_as_string(TARGETS_PATH))

static func finite_number(value: Variant, low: float, high: float) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and value >= low and value <= high

static func valid(data: Variant) -> bool:
	if not data is Dictionary or not data.get("position") is Array or data.position.size() != 3:
		return false
	if not finite_number(data.position[0], -58, 58) or not finite_number(data.position[2], -58, 58):
		return false
	if not finite_number(data.position[1], 0, 20):
		return false
	if not finite_number(data.get("yaw"), -PI, PI) or not finite_number(data.get("pitch"), -0.9, 0.35):
		return false
	if not data.get("collected") is Array or not data.get("discovered") is bool:
		return false
	if not data.get("quest") in ["available", "accepted", "completed"]:
		return false
	if not finite_number(data.get("wood"), 0, 4) or float(data.wood) != floor(float(data.wood)):
		return false
	var allowed: Array = []
	for target in targets():
		if target.kind in ["wood", "bread"]:
			allowed.append(target.id)
	var seen: Array = []
	var wood_count := 0
	for id in data.collected:
		if not id is String or not id in allowed or id in seen:
			return false
		seen.append(id)
		if id.begins_with("wood_"):
			wood_count += 1
	var spent := 3 if data.quest == "completed" else 0
	return int(data.wood) + spent == wood_count
