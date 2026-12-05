extends SceneTree

const Session = preload("res://simulation/session.gd")
var failures: int = 0
var checks: int = 0

func check(condition: bool, label: String) -> void:
	checks += 1
	if not condition:
		failures += 1
		push_error(label)

func funds(world: RefCounted) -> int:
	var total: int = world.treasury
	for person in world.people:
		total += person.money
	return total

func _initialize() -> void:
	var session = Session.new()
	var clock = session.clock
	var world = session.world
	check(clock.total_minutes == 480, "Initial time")
	for speed in [1, 5, 20, 100]:
		clock.total_minutes = 480
		clock.accumulator = 0.0
		clock.set_speed(speed)
		clock.advance(5)
		check(clock.total_minutes == 480 + speed, "Time multiplier %s" % speed)
	clock.accumulator = 0.5
	clock.set_speed(0)
	var before: Dictionary = session.snapshot()
	clock.advance(500)
	check(session.snapshot() == before, "Pause preserves fractional minute")
	clock.advance(-1)
	check(session.snapshot() == before, "Negative delta ignored")
	clock.set_speed(17)
	check(clock.speed == 0, "Unsupported speed rejected")
	clock.total_minutes = 1439
	clock.step()
	check(clock.text() == "1450年 · 第2天 00:00", "Midnight rollover")

	var total := funds(world)
	var bread_total: int = world.bread + world.person_by_id("p5").bread
	check(world.perform("p5", "buy_bread").ok, "Player buys through shared action")
	check(funds(world) == total, "Purchase conserves money")
	check(world.bread + world.person_by_id("p5").bread == bread_total, "Purchase conserves bread")
	check(world.perform("p1", "eat_bread").ok, "NPC uses shared action")
	before = session.snapshot()
	check(not world.perform("missing", "buy_bread").ok, "Unknown person rejected")
	check(not world.perform("p5", "unknown").ok, "Unknown action rejected")
	check(session.snapshot() == before, "Rejected actions do not mutate")
	world.person_by_id("p5").money = 0
	before = session.snapshot()
	check(not world.perform("p5", "buy_bread").ok, "Insufficient money rejected")
	check(session.snapshot() == before, "Failed purchase does not mutate")
	world.bread = 0
	check(not world.perform("p1", "buy_bread").ok, "Empty market rejected")
	world.person_by_id("p5").bread = 0
	check(not world.perform("p5", "eat_bread").ok, "Empty inventory rejected")

	session = Session.new()
	session.clock.advance(3)
	session.world.crisis = true
	before = session.snapshot()
	var path := "user://regression-save.json"
	check(session.save_game(path) == OK, "Save file")
	session.clock.step()
	session.world.perform("p5", "buy_bread")
	check(session.load_game(path) == OK, "Load file")
	check(session.snapshot() == before, "Save round trip restores complete state")
	check(session.save_game(path) == OK, "Replace existing save")
	var restored = Session.new()
	check(restored.load_game(path) == OK, "Load into fresh session")
	for i in range(2000):
		session.clock.step()
		restored.clock.step()
	check(session.snapshot() == restored.snapshot(), "Loaded simulation continues identically")
	before = session.snapshot()
	for kind in ["version", "negative", "duplicate", "missing", "fraction", "overflow", "log"]:
		var invalid: Dictionary = before.duplicate(true)
		match kind:
			"version": invalid.version = 999
			"negative": invalid.world.grain = -1
			"duplicate": invalid.world.people[1].id = invalid.world.people[0].id
			"missing": invalid.clock.erase("minutes")
			"fraction": invalid.world.people[0].bread = 0.5
			"overflow": invalid.clock.minutes = 1e30
			"log": invalid.world.log = [42]
		check(not session.restore(invalid), "Invalid save rejected: " + kind)
		check(session.snapshot() == before, "Invalid save preserves state: " + kind)
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string("{broken")
	file.close()
	check(session.load_game(path) == ERR_FILE_CORRUPT, "Corrupt JSON rejected")
	check(session.snapshot() == before, "Corrupt JSON preserves state")
	check(session.load_game("user://missing-save-test.json") != OK, "Missing file handled")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))

	for crisis in [false, true]:
		session = Session.new()
		session.world.crisis = crisis
		total = funds(session.world)
		var invariant := true
		var max_hunger := 0
		for minute in range(30 * 1440):
			session.clock.step()
			if minute % 60 == 0:
				invariant = invariant and session.validate(session.snapshot())
				for person in session.world.people:
					if person.id != session.world.PLAYER_ID:
						max_hunger = maxi(max_hunger, person.hunger)
		check(invariant, "30-day state invariants, crisis=%s" % crisis)
		check(funds(session.world) == total, "30-day money conservation, crisis=%s" % crisis)
		check(session.world.log.size() <= 30, "Bounded event log")
		check(max_hunger >= 80 if crisis else max_hunger < 40, "Crisis starvation / normal NPC food security")
		check(session.world.bread <= int(session.world.economy.market.bread_capacity), "Production stock bounded")
		print("30 DAYS crisis=%s grain=%d bread=%d treasury=%d max_npc_hunger=%d" % [
			crisis, session.world.grain, session.world.bread, session.world.treasury, max_hunger])
	print("%d checks, %d failures" % [checks, failures])
	quit(0 if failures == 0 else 1)
