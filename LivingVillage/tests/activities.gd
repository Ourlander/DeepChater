extends SceneTree

const Session = preload("res://simulation/session.gd")
const Activities = preload("res://game/activities.gd")
var checks := 0
var failures := 0

func check(value: bool, label: String) -> void:
	checks += 1
	if not value:
		failures += 1
		push_error(label)

func _initialize() -> void:
	var session := Session.new()
	var before := session.snapshot()
	check(not Activities.perform(session, "craft_bedroll").ok, "Craft without wood rejected")
	check(not Activities.perform(session, "place_bedroll", {"position": Vector3.ZERO}).ok, "Place without bedding rejected")
	check(not Activities.perform(session, "pack_bedroll").ok, "Pack without camp rejected")
	check(not Activities.perform(session, "invalid").ok, "Unknown activity rejected")
	check(session.snapshot() == before, "Failures do not mutate state")

	session.exploration.harvests = 4
	session.exploration.wood = 4
	var start: int = session.clock.total_minutes
	check(Activities.perform(session, "craft_bedroll").minutes == 10, "Craft works away from any station")
	check(Activities.perform(session, "craft_bedroll", {"at_workbench": true}).minutes == 8, "Workbench shortens craft")
	check(Activities.perform(session, "craft_bedroll", {"at_workbench": true}).minutes == 6, "Practice and workbench shorten further")
	check(session.exploration.craft_xp == 30 and session.exploration.wood == 1, "Craft consumes material and grows skill")
	check(session.clock.total_minutes == start + 24, "Craft advances world time")

	var person: Dictionary = session.world.person_by_id("p5")
	person.fatigue = 70
	var hunger: int = person.hunger
	start = session.clock.total_minutes
	check(Activities.perform(session, "rest").ok, "Rest without bedding allowed")
	check(session.clock.total_minutes == start + 60, "Rest advances one hour")
	check(person.hunger > hunger, "World needs continue while resting")
	check(person.fatigue < 70, "Field rest still reduces fatigue")
	var field_fatigue: int = person.fatigue

	check(Activities.perform(session, "place_bedroll", {"position": Vector3(4, 0.05, -6)}).ok, "Bedding can be placed anywhere")
	check(session.exploration.camp_pos.size() == 3 and session.exploration.bedrolls == 2, "Placed bedding leaves inventory")
	person.fatigue = 70
	check(Activities.perform(session, "rest").ok, "Rest on bedding")
	check(70 - person.fatigue > 70 - field_fatigue, "Bedding rest recovers more than field rest")
	check(session.exploration.camp_pos.size() == 3, "Camp stays after resting")
	check(Activities.perform(session, "pack_bedroll").ok, "Bedding can be packed")
	check(session.exploration.camp_pos.is_empty() and session.exploration.bedrolls == 3, "Packed bedding returns")
	check(not Activities.perform(session, "pack_bedroll").ok, "Cannot pack twice")

	check(session.validate(session.snapshot()), "Activity state satisfies save invariants")
	check(session.snapshot().version == 2, "Snapshot uses save version 2")
	var restored := Session.new()
	check(restored.restore(JSON.parse_string(JSON.stringify(session.snapshot()))), "Activity JSON round trip")
	check(restored.exploration == session.exploration, "Activity state survives round trip")

	for key in ["wood", "bedrolls", "crafted", "craft_xp"]:
		var invalid: Dictionary = session.snapshot()
		invalid.exploration[key] = invalid.exploration[key] + 1
		check(not session.restore(invalid), "Reject inconsistent " + key)
	var bad_camp: Dictionary = session.snapshot()
	bad_camp.exploration.camp_pos = [0.0, 0.0]
	check(not session.restore(bad_camp), "Reject malformed camp position")
	var bad_day: Dictionary = session.snapshot()
	bad_day.exploration.harvested["wood_01"] = 99999
	check(not session.restore(bad_day), "Reject harvest day in the future")
	var bad_wood: Dictionary = session.snapshot()
	bad_wood.exploration.collected = ["wood_01"]
	check(not session.restore(bad_wood), "Wood cannot hide in one-shot pickups")

	# Version 1 stored wood ids inside `collected` and used a camp_ready flag.
	var legacy: Dictionary = Session.new().snapshot()
	legacy.version = 1
	legacy.exploration = {
		"position": [1.0, 0.05, 2.0], "yaw": 0.2, "pitch": -0.3,
		"collected": ["wood_01", "wood_02", "wood_03", "wood_04"], "wood": 0,
		"quest": "completed", "discovered": true,
		"camp_ready": true, "bedrolls": 0, "crafted": 1, "craft_xp": 10,
	}
	check(restored.restore(legacy), "Version 1 save migrates")
	check(restored.exploration.camp_pos.size() == 3, "Legacy camp flag becomes a camp position")
	check(restored.exploration.harvests == 4 and restored.exploration.collected.is_empty(), "Legacy wood becomes harvest history")
	check(restored.exploration.bedrolls == 0 and restored.exploration.crafted == 1, "Legacy bedding counts preserved")

	print("%d activity checks, %d failures" % [checks, failures])
	quit(0 if failures == 0 else 1)
