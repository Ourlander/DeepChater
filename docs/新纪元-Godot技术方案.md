# 《新纪元》Godot 技术方案

替代 `规划.txt`、`工程说明.txt`、`中期问答.txt` 与 `修订.txt` 中的 UE5 架构部分。引擎已由用户确认为 **Godot 4.x / GDScript**（2026-12-06）。

原则：**不新开工程目录**，在现有 `LivingVillage/` 上演进；已有 6500 行代码与六套测试继续有效。

## 1. UE5 概念 → Godot 做法

| UE5 概念 | Godot 4.x 对应 | 说明 |
| --- | --- | --- |
| Level | `.tscn` 场景 | 一个城镇/一场遭遇各是一个场景 |
| World Partition / Level Streaming | 独立场景 + `get_tree().change_scene_to_file()` | 首切片只有一处村庄，不需要流式加载 |
| UMG | `Control` / `CanvasLayer` | 现有 `exploration.gd` 已用 `CanvasLayer` 搭 HUD |
| Data Asset / Data Table | `data/*.json` + 启动时结构校验 | 沿用 `data/economy.json` 的 `valid_economy()` 模式 |
| SaveGame | 版本化 JSON（现有 `session.gd`） | 已有"先校验、再恢复、临时文件替换"的成熟实现 |
| Enhanced Input | `InputMap.add_action` | 现有 `setup_inputs()` 就是这么做的 |
| Animation Blueprint | `AnimationPlayer` / `AnimationTree` | 首切片只有走路摆腿，够用 |
| Chaos Physics | Godot Physics（可选 Jolt） | — |
| AI Controller + Behavior Tree | `Node` 状态机，必要时自写行为树 | 首切片 NPC 仍是固定站位 |
| Navigation | `NavigationAgent3D` | 首切片不做 NPC 寻路 |
| PCG Framework | 脚本生成 + `MultiMesh` | 现有树木就是脚本循环生成的 |
| GAS | 不引入，用轻量组件 | — |
| Mass Entity | **不引入** | 用分层模拟代替 |
| A\* | 自写（约 40 行）或 `AStar2D` 内置 | 战略地图路线计算 |

## 2. 与现有工程的关系

保留不动：

- `simulation/world_clock.gd`：时间。旅行直接复用它推进。
- `simulation/world.gd`：村庄经济后台。
- `game/exploration.gd` + `exploration_state.gd`：3D 村庄场景，改造成"村庄场景模板"。
- 六套测试。

需要演进：

- `simulation/session.gd`：从"时钟 + 村庄 + 探索"扩成**世界状态根**，存档升到 v3。
- `project.godot`：主场景改为战略地图；村庄 3D 作为可从地图进入的场景。

新增模块（首切片范围内）：

```
LivingVillage/
├── simulation/
│   ├── world_map.gd        # 地点节点 + 道路边，路线计算
│   ├── travel.gd           # 旅行进度、速度档位、补给消耗、事件触发
│   ├── travel_events.gd    # 事件表与权重判定
│   └── building.gd         # 建筑定义 / 配方 / 实例
├── game/
│   ├── strategic_map.gd    # 地图 UI 与交互
│   ├── strategic_map.tscn
│   ├── scene_manager.gd    # 进入/退出 3D 场景的唯一入口
│   └── combat/             # 首切片只需最小近战
└── data/
    ├── world_map.json
    ├── travel_events.json
    ├── buildings.json
    └── recipes.json
```

## 3. 核心数据

### 3.1 地图（`data/world_map.json`）

```json
{
  "locations": [
    {"id": "town_a", "name": "村镇甲", "type": "town", "pos": [120, 200]},
    {"id": "town_b", "name": "村镇乙", "type": "town", "pos": [520, 180]}
  ],
  "roads": [
    {"id": "road_ab", "from": "town_a", "to": "town_b", "minutes": 240,
     "terrain": "forest", "danger": 2, "blocked": false}
  ]
}
```

- 稳定 ID，不用数组下标。
- `minutes` 是旅行耗时的唯一来源；速度档位只缩放它。

### 3.2 旅行状态（运行时）

```gdscript
{
  "active": true,
  "route": ["road_ab"],       # 边序列
  "progress": 0.35,           # 0..1
  "speed": "normal",          # normal / fast / cautious / night
  "remaining_minutes": 156
}
```

推进方式：每次 `world_clock.step()` 一分钟就扣一分钟，跨过检查点按权重 roll 事件。**不要一次性把 12 小时结算成结果**，否则事件与时间会有冲突（`工程说明:209–220` 的告诫）。

### 3.3 建筑三分

| 层 | 内容 | 存放 |
| --- | --- | --- |
| 定义 | 建筑 ID、尺寸、模型、功能插槽 | `buildings.json` |
| 配方 | 材料、技能要求、解锁方式、施工阶段 | `recipes.json` |
| 实例 | 位置、朝向、施工进度、材料已投入、所有权 | 存档 |

施工进度必须是数据，不能是动画状态：`progress: 0.40, stage: "frame"`，重新加载后按数据显示对应阶段模型。

## 4. 场景管理

`scene_manager.gd` 作为 autoload，是**进出 3D 场景的唯一入口**：

```
战略地图 --进入场景(id, context)--> 3D 场景
3D 场景 --完成(result)--> SceneManager 写回 Session --> 战略地图
```

规则：

- 3D 场景**只读 Session、不持真相**。场景里的节点是表现，不是数据。
- 场景结果（伤亡、物品增减、委托完成、建筑进度）统一写回 `Session`，不允许场景自己存盘。
- 写回失败要有明确错误，不允许静默丢弃。

## 5. 存档 v3

```json
{
  "version": 3,
  "clock": { "minutes": 480, "speed": 1.0, "accumulator": 0.0 },
  "world": { "people": [], "grain": 30, "bread": 20, "treasury": 100 },
  "map": { "current": "town_a", "visited": ["town_a"] },
  "travel": { "active": false, "route": [], "progress": 0.0 },
  "player": { "position": [0.0, 0.05, 7.0], "money": 25, "inventory": {} },
  "buildings": [ { "id": "b_001", "def": "wood_house", "pos": [10, 0, -4],
                   "progress": 0.4, "stage": "frame", "materials": {"wood": 20} } ],
  "scene": { "collected": [], "wood": 0, "harvested": {}, "camp_pos": [] }
}
```

- 版本 3 必须能读版本 2：缺 `map`/`travel`/`player`/`buildings` 时补默认值。
- 未知版本继续拒绝加载（这是现有行为，保留）。
- 新增字段后，`validate()` 要同步扩，并补一条迁移测试。

## 6. 首切片任务拆分

按依赖顺序，每一项都能单独运行、单独验收。

| 编号 | 内容 | 验收 |
| --- | --- | --- |
| S0 | 世界状态与存档 v3（不新增玩法） | v3 往返一致；v2 档可迁移；未知版本仍拒绝 |
| S1 | 战略地图 + 路线计算 + 旅行推进（无遭遇） | 从甲点乙点，时间正确推进，中途可暂停 |
| S2 | 旅行事件 + 劫匪 + 3D 场景切换与结果回写 | 遇劫→进场景→结束→回地图，状态一致 |
| S3 | 建筑配方 + 木屋 + 施工 + 存档 | 学配方→集材料→放置→施工→重启后仍在 |
| S4 | 整合验收 | 保存→重启→旅行与建筑状态全部恢复 |

## 7. 明确不做（首切片）

- 完整战斗系统（只做够用的最小近战）。
- 技能树、职业成长。
- 经济系统重做（保留现有后台，不加新产业）。
- 真实历史地图与欧洲地形。
- NPC 日程、寻路、对话分支。
- 多区域、多城镇扩展。

## 8. 三个风险

1. **存档结构膨胀。** 每加一个玩法就加一段 JSON，很快会失控。对策：S0 先把 schema 定死，后续只加可选字段，不改已有字段语义。
2. **场景切换丢状态。** 只要允许场景自己存盘，就一定会出现两份状态。对策：`SceneManager` 单一入口，场景不碰 `FileAccess`。
3. **现有测试被结构改动打穿。** 现有回归/经济/活动/探索测试都依赖 `Session` 的字段。对策：**只加字段，不改已有字段名与语义**；S0 完成后先跑一遍全量测试再往下做。
