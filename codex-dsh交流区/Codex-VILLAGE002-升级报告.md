# VILLAGE-002：托斯卡纳垂直切片 V0.2

负责人：Codex。日期：2026-12-06。状态：实施中，尚未整体验收。

## A：修改前审查

- 根目录是唯一 Unity 工程，版本 6000.3.29f1。
- 实际使用 Built-in，不是用户要求的 URP；没有 Input System 包，现用 Legacy Input。
- 六栋住宅复制同一 FBX。该资产有墙体厚度、瓦片和简单室内，但建筑类型不足。
- 广场、水井、棚屋、农作物及玩家大多为基础几何体；不能作为最终美术。
- 没有教堂、酒馆、铁匠铺、职业 NPC、骨骼、Animator、日程或统一交互接口。
- 已有第三人称移动、奔跑、跳跃、避障镜头、拾取、自由休息、自由放置棚屋及独立村庄存档，应保留。
- 前轮 18 项运行断言通过仅是旧原型基线，不是 V0.2 验收结果。

## 实施边界

按 A–I 顺序推进。先检查布局与建筑，再进入人物阶段；每阶段运行 Unity 检查。
使用新建 Blender 脚本及 FBX/Prefab；原始材料和冻结的 Godot 工程只读。
村庄历史环境改为用户最新要求的约 1500 年，非考古复原；战略地图时间与存档不变。

## 验证、交付及未完成

### 已落地的变化

| 项目 | 修改前 | 当前实现 |
| --- | --- | --- |
| 渲染 | Built-in / Standard | URP 17.3.0 / Lit、4x MSAA、复用材质与法线贴图 |
| 建筑 | 同一住宅六次复制 | 保留旧样板住宅；五种住宅、酒馆、铁匠铺、教堂及钟楼的新 FBX / Prefab |
| 网格 | 旧住宅较完整，公共建筑缺失 | 厚墙围合、实际门窗洞口、曲面 coppi、木梁、室内桌凳；两层住宅带楼梯及楼板开口 |
| 地形布局 | 单一路径、平坦中心 | 北侧台地、教堂/作坊/酒馆/田地支路 |
| 人物 | 胶囊身体、球头、手动摆臂 | 四类原创低多边形蒙皮研究模型，15 骨骼；玩家使用农民，三名居民有职业差异 |
| 动画 | 无 Animator | Generic Animator + Speed Blend Tree，Idle/Walk/Run 初稿 |
| 交互 | 拾取专用逻辑 | 增加 IInteractable、范围和视线检测、共用提示；NPC 交谈、饮水、木材交易与购买食物 |
| 生活闭环 | 枯枝→棚屋 | 保留原闭环，增加两木材→三钱币→购买食物→食用→保存恢复 |
| NPC | 无 | 三名居民日程研究：工作/午休/回家目标、交谈打断、远距离降频 |

### 新增模型清单

- Residence1–5：低矮单层、两层长屋、狭长屋、带侧棚宽屋、较紧凑两层屋。
- Tavern：桌凳、吧台、酒桶、开放壁炉和招牌网格。
- Smithy：有棚工作区、炉膛、烟囱、铁砧、锤子及工作台。
- ParishChurch：朴素单殿、钟楼、祭坛、十字架和长凳。
- Farmer / Woman / Smith / Guard：有独立鞋、腰带、帽饰/头巾、铁匠围裙或守卫外衣的初稿。
- 所有均为项目原创，纹理复用 Poly Haven CC0；授权与来源见村庄 `Art/ASSET_SOURCES.md`。

### 新增及修改文件

- `tools/village/build_architecture.py`、`build_people.py`、`source/*.blend`：可重新生成的源资产。
- `Assets/NewEra/Editor/VillageBuild.cs`：导入、布局、材质、碰撞、Prefab、Animator 和构建。
- `Assets/NewEra/Village/Art/Architecture/*.fbx`、`Art/People/*.fbx`、法线贴图及来源说明。
- `Assets/NewEra/Village/Prefabs/Architecture/*`、`Prefabs/People/*`、`Animation/*`、`Settings/*`、`Materials/*`、`Scenes/TuscanVillage.unity`。
- `VillagePlayer.cs`、`VillageSession.cs`、`VillageState.cs`，新增 `IInteractable.cs`、`InteractionController.cs`、`InteractableObject.cs`、`VillagerRoutine.cs`。
- 包清单与锁文件、Graphics/Quality/Build Settings；URP 自动生成配置见任务索引登记。所有新增 Unity 资源包含 meta。

### 实际测试

- Blender 4.5.3：8 栋建筑和 4 类人物导出成功。
- Unity Windows Development Build：`Build Finished, Result: Success`，日志 `Logs/village-v02-final-build.log`。
- 运行回归：37 项断言通过，`VILLAGE_RUNTIME_PASS`。包括旧移动/跳跃/拾取/存档/室内镜头/墙体碰撞、新网格/URP/骨骼/Animator/交谈范围/交易拒绝/交易闭环/存档往返。
- 实际截图检查发现并修复了新模型导入放大 100 倍、骨骼欧拉曲线导致姿势翻转；不能仅靠“组件存在”的测试判断动画质量。
- 这不是逐帧步态、脚底接触、各栋门洞、人工输入、长时间性能或地图兼容性的完整验收。

### 已知问题及未完成

- **V0.2 不达最终验收标准**。目前仍是可运行迭代版，不是商业游戏美术交付。
- 建筑表面偏粗糙，局部瓦面外观、接缝、窗比例、屋顶法线、室内家具和门扇仍需修整。未完成完整模块化墙段目录、LOD 和遮挡烘焙。
- 新建筑洞口已建模，但只对旧样板住宅做过自动进门/挡墙测试；新建筑逐栋实走未完成。
- 人物只是低多边形蒙皮初稿；脸部、布料、发型、权重、手指、身体差异与专业质感不足，不能称高质量角色已完成。
- 仅三个基础动画初稿，未实现 Turn/Interaction/PickUp/Carry/Sit/Work/Talk 完整动画；脚步锁定、滑步与循环尚未专项验收。
- 门和座位仅有接口分支，场景尚未配置可验收实例；不能宣称开门/坐下完成。
- 交易属于供应木材/购买食物的最小流程，不是锻造配方、金属加工、完整商店或任务系统。
- 拾取仍走旧逻辑，尚未统一到 IInteractable；没有搬运/放下物品。
- NPC 无 NavMesh 寻路，只有小范围作者指定目标；受碰撞阻挡会停住。日程读取村庄时间，但居民位置/日程未存档。只有三名 NPC，加玩家共四种模型；未完成七类人物。
- 无葡萄园、合格橄榄/柏树、溪流、环境音、炊烟、粒子及成熟农业细节。
- URP 是全项目设置；已另行构建旧战略地图并通过 `MAP_RUNTIME_PASS v2/migration/determinism/rejection-memory-disk/rate/calendar/arrival/screenshot`，800×586 截图已查看正常；源码未改。退出日志存在 Unity Development Player 的 MemoryLeaks 汇总，未做专项分析，不宣称无引擎级警告。
- 本轮不执行 Git 提交或推送，Git 提交记录：无。保留根 README 已删除状态及其他参与者文件。

### 最后复验

- `Logs/village-v02-small.log`：最终建筑法线修复后 800×600 下 37 项通过，已查看教堂近景，修复前墙体缺失不再出现。
- `Logs/village-v02-final*.png`：1280×800 广场、室内、人物、教堂、铁匠铺截图；最终几何修复以 `village-v02-small*.png` 为准。
- `Logs/map-urp-build.log` / `Logs/map-urp.log` / `Logs/map-urp.png`：地图兼容构建、运行和截图。
- `Build/VillagePreview/NewEra.exe`：当前可运行迭代；不是正式 V0.2 美术验收版。
- Unity 与测试玩家进程已退出；Unity 实例占用释放，文件范围仍由 Codex 负责。下一轮应先修人物/建筑质量与新增住宅通行，再补全交互，不应扩展大地图。
