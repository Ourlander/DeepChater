extends RefCounted
signal minute_changed(total_minutes: int)
var total_minutes: int = 480
var speed: float = 1.0
var accumulator: float = 0.0
func advance(delta: float) -> void:
	if not is_finite(delta) or delta <= 0.0 or speed <= 0.0:
		return
	accumulator += delta * 0.2 * speed
	while accumulator >= 1.0:
		accumulator -= 1.0
		step()
func step() -> void:
	total_minutes += 1
	minute_changed.emit(total_minutes)
func text() -> String:
	return "1450年 · 第%d天 %02d:%02d" % [total_minutes / 1440 + 1, (total_minutes % 1440) / 60, total_minutes % 60]

func set_speed(value: float) -> void:
	if value in [0.0, 1.0, 5.0, 20.0, 100.0]:
		speed = value
