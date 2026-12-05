extends SceneTree
func _initialize() -> void:
	var c = preload("res://simulation/world_clock.gd").new()
	var w = preload("res://simulation/world.gd").new()
	var ok: bool = c.total_minutes == 480 and w.people.size() == 5
	c.speed = 0
	c.advance(10)
	ok = ok and c.total_minutes == 480
	c.speed = 5
	c.advance(1)
	ok = ok and c.total_minutes == 481
	c.total_minutes = 1439
	c.step()
	ok = ok and c.total_minutes == 1440
	var p: Dictionary = w.people[4]
	var money: int = p.money + w.treasury
	ok = ok and w.buy(p) and p.money + w.treasury == money
	ok = ok and w.eat(p)
	print("PASS" if ok else "FAIL")
	quit(0 if ok else 1)
