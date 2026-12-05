extends RefCounted
const PLAYER_ID := "p5"
var economy: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/economy.json"))
var people: Array = JSON.parse_string(FileAccess.get_file_as_string("res://data/people.json"))
var grain: int = 30
var bread: int = 20
var treasury: int = 100
var crisis: bool = false
var log: Array[String] = []
var current_minute: int = 480
var work_days: Dictionary = {}
var pending_workers: Array[String] = []

func _init() -> void:
	assert(valid_economy(economy), "Invalid data/economy.json")
	grain = int(economy.initial.grain)
	bread = int(economy.initial.bread)
	treasury = int(economy.initial.treasury)
	for person in people:
		for key in ["money", "bread", "hunger", "fatigue"]:
			person[key] = int(person[key])

static func valid_economy(data: Variant) -> bool:
	if not data is Dictionary:
		return false
	for section in ["initial", "needs", "market", "jobs"]:
		if not data.get(section) is Dictionary:
			return false
	var fields := {
		"initial": ["grain", "bread", "treasury"],
		"needs": ["hourly_hunger", "eat_threshold", "bread_relief"],
		"market": ["minimum_price", "maximum_price", "stock_per_price_step", "reserve", "bread_capacity"],
	}
	for section in fields:
		for key in fields[section]:
			if not valid_amount(data[section].get(key)):
				return false
	if not valid_amount(data.get("settlement_hour")) or not valid_amount(data.get("crisis_grain_output")):
		return false
	if data.settlement_hour < 9 or data.settlement_hour > 23:
		return false
	if data.market.minimum_price < 1 or data.market.minimum_price > data.market.maximum_price or data.market.stock_per_price_step < 1:
		return false
	if data.needs.hourly_hunger < 1 or data.needs.eat_threshold < 1 or data.needs.eat_threshold > 100 or data.needs.bread_relief < 1:
		return false
	if data.jobs.is_empty():
		return false
	for job_id in data.jobs:
		var job: Variant = data.jobs[job_id]
		if not job_id is String or not job is Dictionary:
			return false
		for key in ["hour", "grain_cost", "grain_output", "bread_output"]:
			if not valid_amount(job.get(key)):
				return false
		if job.hour < 8 or job.hour >= data.settlement_hour or job.bread_output > data.market.bread_capacity:
			return false
		if job.bread_output > 0 and (job.grain_cost < 1 or int(job.bread_output) % int(job.grain_cost) != 0):
			return false
	return true

static func valid_amount(value: Variant) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and value >= 0 and value <= 1000000 and float(value) == floor(float(value))

func person_by_id(person_id: String) -> Dictionary:
	for person in people:
		if person.id == person_id:
			return person
	return {}

func perform(person_id: String, action_id: String) -> Dictionary:
	var person := person_by_id(person_id)
	if person.is_empty():
		return {"ok": false, "message": "人物不存在"}
	match action_id:
		"work":
			return work(person)
		"buy_bread":
			if bread <= 0:
				return {"ok": false, "message": "市场面包售罄"}
			if person.money < price():
				return {"ok": false, "message": "资金不足"}
			buy(person)
			return {"ok": true, "message": person.name + " 购买了面包"}
		"eat_bread":
			if not eat(person):
				return {"ok": false, "message": "没有面包"}
			return {"ok": true, "message": person.name + " 吃了面包"}
	return {"ok": false, "message": "未知行为"}
func price() -> int:
	return clampi(int(economy.market.maximum_price) - bread / int(economy.market.stock_per_price_step),
		int(economy.market.minimum_price), int(economy.market.maximum_price))

func work(person: Dictionary) -> Dictionary:
	var day := current_minute / 1440
	if work_days.get(person.id, -1) == day:
		return {"ok": false, "message": "今天已完成工作"}
	var hour := (current_minute % 1440) / 60
	if hour < 8 or hour >= int(economy.settlement_hour):
		return {"ok": false, "message": "尚未开工或今日结算已结束"}
	if not economy.jobs.has(person.job):
		return {"ok": false, "message": "没有对应工作"}
	var job: Dictionary = economy.jobs[person.job]
	var cost := int(job.grain_cost)
	var output := int(job.bread_output)
	if output > 0:
		# Whole recipe units only; excess stock shifts the baker to shop service.
		var unit_output := output / maxi(1, cost)
		var units := mini(cost, (int(economy.market.bread_capacity) - bread) / maxi(1, unit_output))
		cost = maxi(0, units)
		output = cost * unit_output
	if grain < cost:
		return {"ok": false, "message": "原料不足，无法工作"}
	grain -= cost
	grain += int(economy.crisis_grain_output if crisis and person.job == "农民" else job.grain_output)
	bread += output
	work_days[person.id] = day
	if not person.id in pending_workers:
		pending_workers.append(person.id)
	return {"ok": true, "message": person.name + " 完成了" + person.job + "工作"}

func settle_income() -> void:
	if pending_workers.is_empty():
		return
	# Equal cooperative shares return market receipts without creating money.
	var share := maxi(0, treasury - int(economy.market.reserve)) / pending_workers.size()
	for person_id in pending_workers:
		person_by_id(person_id).money += share
		treasury -= share
	record("工作结算：每人 %d 钱币，%d 人" % [share, pending_workers.size()])
	pending_workers.clear()

func food_status() -> String:
	if bread == 0:
		return "面包售罄"
	if grain < int(economy.jobs["面包师"].grain_cost):
		return "粮食不足"
	for person in people:
		if person.id != PLAYER_ID and person.hunger >= 80:
			return "居民断粮"
	return "供应正常"
func record(message: String) -> void:
	log.push_front(message)
	if log.size() > 30:
		log.pop_back()
func buy(p: Dictionary) -> bool:
	var cost := price()
	if bread <= 0 or p.money < cost:
		return false
	bread -= 1
	p.money -= cost
	treasury += cost
	p.bread += 1
	return true
func eat(p: Dictionary) -> bool:
	if p.bread <= 0:
		return false
	p.bread -= 1
	p.hunger = maxi(0, p.hunger - int(economy.needs.bread_relief))
	return true
func tick(minute: int) -> void:
	current_minute = minute
	if minute % 60 != 0:
		return
	var hour := (minute % 1440) / 60
	var previous_status := food_status()
	for person in people:
		if person.id != PLAYER_ID and economy.jobs.has(person.job) and hour == int(economy.jobs[person.job].hour):
			var outcome := perform(person.id, "work")
			record(outcome.message)
	if hour == int(economy.settlement_hour):
		settle_income()
	for p in people:
		p.hunger = mini(100, p.hunger + int(economy.needs.hourly_hunger))
		p.fatigue = clampi(p.fatigue + (4 if hour >= 6 and hour < 20 else -12), 0, 100)
		if p.id != PLAYER_ID and p.hunger >= int(economy.needs.eat_threshold):
			if p.bread == 0:
				perform(p.id, "buy_bread")
			var result := perform(p.id, "eat_bread")
			if result.ok:
				record(result.message)
	var next_status := food_status()
	if next_status != previous_status:
		record("村庄供应：" + next_status)
