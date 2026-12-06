extends RefCounted

# Exploration state (v2).
#
# Migration: version 1 stored a flat `collected` list plus a `camp_ready` flag.
# Version 2 splits one-shot pickups from regenerating wood and stores the camp
# position, so a bedroll can be picked up and moved. `harvests` keeps the total
# wood ever collected, which preserves the conservation check across sessions.

const TARGETS_PATH := "res://data/exploration.json"
const DEFAULT_CAMP := [-24.0, 0.0, -20.5]
const DAY_LIMIT := 1000000000
const MAX_RESOURCE := 400

static func initial() -> Dictionary:
	return {
		"position": [0.0, 0.05, 7.0],
		"yaw": 0.0, "pitch": -0.22,
		"collected": [], "wood": 0,
		"quest": "available", "discovered": false,
		"bedrolls": 0, "crafted": 0, "craft_xp": 0,
		"harvested": {}, "harvests": 0,
		"camp_pos": [],
	}

static func targets() -> Array:
	return JSON.parse_string(FileAccess.get_file_as_string(TARGETS_PATH))

static func ids_of(kind: String) -> Array:
	var ids: Array = []
	for target in targets():
		if target.kind == kind:
			ids.append(target.id)
	return ids

static func finite_number(value: Variant, low: float, high: float) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and value >= low and value <= high

static func whole_number(value: Variant, low: int, high: int) -> bool:
	return finite_number(value, low, high) and float(value) == floor(float(value))

static func valid(data: Variant, day_limit: int = DAY_LIMIT) -> bool:
	if not data is Dictionary:
		return false
	if not data.get("position") is Array or data.position.size() != 3:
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
	var one_shot := ids_of("bread")
	var seen: Array = []
	for id in data.collected:
		if not id is String or not id in one_shot or id in seen:
			return false
		seen.append(id)
	if not data.get("harvested") is Dictionary:
		return false
	var harvestable := ids_of("wood")
	for id in data.harvested:
		if not id is String or not id in harvestable:
			return false
		if not whole_number(data.harvested[id], 0, day_limit):
			return false
	for key in ["wood", "bedrolls", "crafted", "craft_xp"]:
		if not whole_number(data.get(key, 0), 0, MAX_RESOURCE):
			return false
	if not whole_number(data.get("harvests", 0), 0, 100000):
		return false
	if int(data.get("craft_xp", 0)) != int(data.get("crafted", 0)) * 10:
		return false
	if not data.get("camp_pos") is Array or not (data.camp_pos.size() == 0 or data.camp_pos.size() == 3):
		return false
	if data.camp_pos.size() == 3:
		if not finite_number(data.camp_pos[0], -58, 58) or not finite_number(data.camp_pos[2], -58, 58):
			return false
		if not finite_number(data.camp_pos[1], 0, 20):
			return false
	var placed := 1 if data.camp_pos.size() == 3 else 0
	if int(data.get("bedrolls", 0)) + placed != int(data.get("crafted", 0)):
		return false
	var spent := (3 if data.quest == "completed" else 0) + int(data.get("crafted", 0))
	return int(data.wood) + spent == int(data.get("harvests", 0))

static func normalized(data: Variant) -> Dictionary:
	var result := initial()
	var source: Dictionary = {}
	if data is Dictionary:
		source = data.duplicate(true)
	if not source.has("harvests"):
		# Version 1 kept wood ids inside `collected` and had no harvest counter.
		var harvests := 0
		var harvested: Dictionary = {}
		var kept: Array = []
		var harvestable := ids_of("wood")
		var collected: Variant = source.get("collected", [])
		if collected is Array:
			for id in collected:
				if id in harvestable:
					harvests += 1
					harvested[id] = 0
				else:
					kept.append(id)
		source["harvests"] = harvests
		source["harvested"] = harvested
		source["collected"] = kept
	if not source.has("camp_pos"):
		source["camp_pos"] = DEFAULT_CAMP.duplicate() if bool(source.get("camp_ready", false)) else []
	source.erase("camp_ready")
	result.merge(source, true)
	# Normalise numeric types without turning hostile values into valid ones.
	for key in ["wood", "bedrolls", "crafted", "craft_xp", "harvests"]:
		var value: Variant = result.get(key)
		if (value is int or value is float) and is_finite(float(value)) and float(value) == floor(float(value)):
			result[key] = int(value)
	var harvested: Variant = result.get("harvested")
	if harvested is Dictionary:
		for id in harvested.keys():
			var day: Variant = harvested[id]
			if (day is int or day is float) and is_finite(float(day)) and float(day) == floor(float(day)):
				harvested[id] = int(day)
	return result
