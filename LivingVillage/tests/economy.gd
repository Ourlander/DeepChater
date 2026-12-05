extends SceneTree

const Session = preload("res://simulation/session.gd")
const World = preload("res://simulation/world.gd")
var checks := 0
var failures := 0

func check(condition: bool, label: String) -> void:
	checks += 1
	if not condition:
		failures += 1
		push_error(label)

func run_days(session: RefCounted, count: int) -> void:
	for minute in range(count * 1440):
		session.clock.step()

func _initialize() -> void:
	var session = Session.new()
	var world = session.world
	check(World.valid_economy(world.economy), "Default economy configuration valid")
	for kind in ["missing", "zero_divisor", "fractional", "hours", "capacity", "recipe"]:
		var bad: Dictionary = world.economy.duplicate(true)
		match kind:
			"missing": bad.erase("needs")
			"zero_divisor": bad.market.stock_per_price_step = 0
			"fractional": bad.initial.grain = 0.5
			"hours": bad.jobs["农民"].hour = 23
			"capacity": bad.market.bread_capacity = 1
			"recipe": bad.jobs["面包师"].grain_cost = 0
		check(not World.valid_economy(bad), "Invalid configuration rejected: " + kind)
	var initial_grain: int = world.grain
	check(world.perform("p1", "work").ok, "Farmer works")
	check(world.grain == initial_grain + 12, "Farmer produces grain")
	var before: Dictionary = session.snapshot()
	check(not world.perform("p1", "work").ok, "Duplicate work rejected")
	check(session.snapshot() == before, "Duplicate work leaves state unchanged")
	world.current_minute = 9 * 60
	var initial_bread: int = world.bread
	check(world.perform("p2", "work").ok, "Baker works")
	check(world.grain == initial_grain and world.bread == initial_bread + 24, "Baking consumes grain and produces bread")
	check(world.perform(world.PLAYER_ID, "work").ok, "Player can work for income")
	before = session.snapshot()
	world.grain = 0
	world.work_days.erase("p2")
	check(not world.perform("p2", "work").ok, "No free bread without grain")
	check(session.restore(before), "Restore work state")
	var restored = Session.new()
	check(restored.restore(session.snapshot()), "Pending income can be restored")
	world.settle_income()
	restored.world.settle_income()
	check(session.snapshot() == restored.snapshot(), "Pending income settles identically after load")
	check(world.person_by_id(world.PLAYER_ID).money > 25, "Player receives earned share")
	before = session.snapshot()
	world.settle_income()
	check(session.snapshot() == before, "Income cannot be claimed twice")
	var invalid: Dictionary = before.duplicate(true)
	invalid.world.work_days["p1"] = 999
	check(not session.restore(invalid), "Future work day rejected")
	invalid = before.duplicate(true)
	invalid.world.pending_workers = ["p1", "p1"]
	check(not session.restore(invalid), "Duplicate pending workers rejected")
	world.current_minute = 12 * 60
	check(not world.perform("p3", "work").ok, "Work after settlement rejected")

	session = Session.new()
	session.world.person_by_id("p1").job = "无业"
	run_days(session, 15)
	check(session.world.bread == 0, "No farmer eventually stops food supply")
	session = Session.new()
	session.world.person_by_id("p2").job = "无业"
	run_days(session, 5)
	check(session.world.bread == 0, "No baker means no bread production")
	check(session.world.grain > 30, "Farmer still produces without baker")
	session = Session.new()
	session.world.treasury = 0
	check(session.world.perform("p1", "work").ok, "Work with empty treasury")
	session.world.settle_income()
	check(session.world.treasury == 0 and session.world.person_by_id("p1").money == 20, "Empty treasury never creates wage money")

	# Extend the deterministic normal scenario beyond the initial food reserves.
	session = Session.new()
	var sustainable := true
	var conserved := true
	for hour in range(180 * 24):
		for minute in range(60):
			session.clock.step()
		var money: int = session.world.treasury
		for person in session.world.people:
			money += person.money
			if person.id != session.world.PLAYER_ID:
				sustainable = sustainable and person.hunger < 40 and person.money >= 0
		conserved = conserved and money == 220
	check(sustainable, "180-day normal NPC food security")
	check(conserved, "180-day hourly money conservation")
	check(session.validate(session.snapshot()), "180-day valid state")
	print("%d economy checks, %d failures" % [checks, failures])
	quit(0 if failures == 0 else 1)
