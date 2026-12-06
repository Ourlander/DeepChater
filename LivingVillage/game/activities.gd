extends RefCounted

# Activity consequences. Spatial checks stay in the scene; this module only
# decides time cost and state effects, so the same action can run anywhere.
#
# Freedom rules (docs/玩家探索优先.md):
# - Resting never requires a bedroll; a bedroll only improves the recovery.
# - Basic crafting needs materials, not a fixed station; the workbench shortens it.
# - A bedroll can be placed at the player's position and packed up again.

const BASE_CRAFT_MINUTES := 10
const FASTEST_CRAFT_MINUTES := 6
const PLACE_MINUTES := 5
const PACK_MINUTES := 3
const REST_MINUTES := 60
const REST_WITH_BEDROLL := 35
const REST_WITHOUT_BEDROLL := 15

static func craft_minutes(state: Dictionary, at_workbench: bool) -> int:
	var minutes := BASE_CRAFT_MINUTES
	if at_workbench:
		minutes -= 2
	if int(state.get("crafted", 0)) >= 2:
		minutes -= 2
	return maxi(FASTEST_CRAFT_MINUTES, minutes)

static func rest_relief(state: Dictionary) -> int:
	return REST_WITH_BEDROLL if state.get("camp_pos", []).size() == 3 else REST_WITHOUT_BEDROLL

static func describe(action: String, state: Dictionary, at_workbench: bool) -> String:
	match action:
		"craft_bedroll":
			return "制作简易铺盖" + ("（工作台）" if at_workbench else "")
		"place_bedroll":
			return "就地铺开铺盖"
		"pack_bedroll":
			return "收起铺盖"
		"rest":
			return "休息一小时"
	return action

static func perform(session: RefCounted, action: String, context: Dictionary = {}) -> Dictionary:
	var state: Dictionary = session.exploration
	var at_workbench := bool(context.get("at_workbench", false))
	var minutes := 0
	var text := ""
	match action:
		"craft_bedroll":
			if int(state.get("wood", 0)) < 1:
				return {"ok": false, "message": "需要一份木料制作铺盖支架"}
			minutes = craft_minutes(state, at_workbench)
			text = "制成一套简易铺盖，手艺经验 +10"
		"place_bedroll":
			if state.get("camp_pos", []).size() == 3:
				return {"ok": false, "message": "这里已经布置好铺盖"}
			if int(state.get("bedrolls", 0)) < 1:
				return {"ok": false, "message": "需要一套简易铺盖"}
			if not context.get("position") is Vector3:
				return {"ok": false, "message": "缺少布营位置"}
			minutes = PLACE_MINUTES
			text = "铺开铺盖，就地扎营"
		"pack_bedroll":
			if state.get("camp_pos", []).size() != 3:
				return {"ok": false, "message": "没有可收起的铺盖"}
			minutes = PACK_MINUTES
			text = "收起铺盖，继续赶路"
		"rest":
			minutes = REST_MINUTES
			text = "在铺盖上休息了一小时" if state.get("camp_pos", []).size() == 3 else "在野外歇了一小时，恢复有限"
		_:
			return {"ok": false, "message": "未知活动"}
	# Time advances first, then the effect lands, so an interruption can never
	# leave materials spent without the world moving forward.
	for minute in range(minutes):
		session.clock.step()
	match action:
		"craft_bedroll":
			state.wood = int(state.wood) - 1
			state.bedrolls = int(state.bedrolls) + 1
			state.crafted = int(state.crafted) + 1
			state.craft_xp = int(state.craft_xp) + 10
		"place_bedroll":
			var at: Vector3 = context.position
			state.bedrolls = int(state.bedrolls) - 1
			state.camp_pos = [clampf(at.x, -57.0, 57.0), maxf(0.0, at.y), clampf(at.z, -57.0, 57.0)]
		"pack_bedroll":
			state.camp_pos = []
			state.bedrolls = int(state.bedrolls) + 1
		"rest":
			var person: Dictionary = session.world.person_by_id("p5")
			person.fatigue = maxi(0, int(person.fatigue) - rest_relief(state))
	return {"ok": true, "message": text, "minutes": minutes}
