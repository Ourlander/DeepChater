# ART-025 十种建筑与公共设施模板

Codex，2026-12-07。结构候选生产与自动检查完成，释放编辑范围和 Unity 占用。无购买、Git 提交或推送。

## 交付

新增十种独立结构，不是换色计数。连同此前五种，登记共十五种候选，均不因结构通过而视为最终美术成品。

| ID | 模板 | Blender FBX 三角面 | 特点 |
| --- | --- | ---: | --- |
| ARC-TS-003 | PoorCottage 贫困小屋 | 35104 | 厚墙、真实门窗洞、门轴、灰泥残片、室内空腔 |
| ARC-TS-010 | HayShed 干草棚 | 24632 | 高木架、通风后板、侧栏、敞口 |
| ARC-TS-011 | Stable 马厩 | 47112 | 宽入口、侧栏位/草架、厚墙、通道 |
| ARC-TS-014 | ChickenHouse 鸡舍 | 14264 | 架空木壳、真实小洞、带横档坡道 |
| ARC-TS-016 | CartShelter 车棚 | 30396 | 宽跨木架、后板、无中央前柱 |
| ARC-TS-037 | StoneWell 石井 | 13404 | 中空井圈、压顶、卷扬、绳 |
| ARC-TS-039 | PublicOven 公共烤炉 | 14214 | 中空穹顶、拱口、储柴空间、烟道 |
| ARC-TS-040 | WashBasin 洗衣池 | 6047 | 开口池、搓洗斜面、拱龛、踏步 |
| ARC-TS-041 | AnimalTrough 饮水槽 | 1664 | 开口长槽、供水柱、出水嘴、排沟 |
| ARC-TS-043 | NoticeBoard 公告板 | 5188 | 木板、立柱、瓦雨罩、空白公告载体 |

Blender 回读主模型共192025面；Unity主网格192015面，导入时剔除少量退化面，不混用计数。共57部件、10总装Prefab、10定义、10个主`.blend`及FBX。六种带瓦顶模板各另有两级远距屋顶，不是整栋LOD。

## 文件与对比

- 新增 `tools/village/build_village_batch.py`、`batch_geometry.py`、`batch_rural.py`、`batch_civic.py`。
- 新增 `tools/village/source/VillageBatch/**`：十种源、FBX、逐项和汇总manifest、共用纹理。
- 新增 `Assets/NewEra/BuildingTemplates/VillageBatch/**`：模型、定义、总装/部件、检查场景、运行检查组件和README。
- 新增 `Assets/NewEra/Editor/VillageBatchBuild.cs`、`VillageBatchPlayCheck.cs`及meta。
- 修改 `docs/美术资产/资产登记.json`、任务索引、根交接。
- 原先无本轮十种独立模板；现有累计施工阶段、碰撞、站位、部件、总装与检查场景。未替换主村庄场景、未修改旧模板/人物/公共接口/DSH地图。

模型为本轮Blender自制网格，共用既有木材流程与材质。参考本地`建模资产.txt`与DSH`docs/资料库/托斯卡纳/05-聚落形态与建筑.md`；具体尺寸构造为设计推测，非实测历史复原。没有下载商店资产或导入Mixamo。

## 实测

1. Blender4.5.3：`--python-exit-code 1 --python tools/village/build_village_batch.py -- --register`；`Logs/art025-blender-final.log`末项`BATCH_MODEL_PASS count=10 triangles=192025`，错误日志为空。逐个FBX空场景回读，检查UV、网格、三角面、有限坐标和尺度。
2. Unity6000.3.29f1：`-batchmode -quit -executeMethod VillageBatchBuild.Run`；`Logs/art025-unity-final.log`十项物理通过，`BATCH_TEMPLATE_PASS count=10 triangles=192015`，退出0。检查施工开关、LOD面数递减、站位胶囊、关门阻挡、水井/池槽空腔及烤炉口射线。
3. Unity实际Play：`-batchmode -executeMethod VillageBatchPlayCheck.Run -batchAcceptance`；`Logs/art025-play-final.log`十项通过，`Logs/VillageBatch/play-result.txt`为`BATCH_PLAY_PASS count=10 totalTravelled=32.32394`。用既有CharacterController移动，不是只改Transform。
4. 小屋开门进出；干草棚/马厩/车棚进出；其余走近设施站位。每项独立传送到起点，**不是连续穿越村庄或全角度遍历**。
5. 十种正反面截图已通过拼图检查：`Logs/VillageBatch/contact-sheet.png`；另看运行近景`play-PoorCottage.png`。还有`all-ten.png`及十项`play-*.png`。像素非空检查不代表美术合格。
6. 修正车棚无柱入口残留垫石、灰泥过规整轮廓、瓦顶施工阶段；最终模型重新生成、重新跑静态和Play检查。独立截图隐藏其他模板并加检查地面。
7. 场景`Assets/NewEra/BuildingTemplates/VillageBatch/Scenes/TenTemplatesReview.unity`保留第三人称操控，复用InteractionController，小屋门接E交互。自动测试调用同一交互接口，未人工逐键验收。

## 未完成与限制

- **近景石墙三角面明暗明显、砌块重复**；灰泥仍简化，烤炉分段、磨损及材质层次不足。不是精修商业成品，尤其不能声称刺客信条级别。
- 棚舍结构和跨度不同，但木构/瓦顶语言仍相近，需地域细节与非规则变体。
- 没有新内饰库、家畜、NPC、动画、声音。除小屋门外，没有打水、烘焙、洗衣、喂养、公告任务或交易。
- 池槽无水面/流体、井绳无动力学、烤炉铲目前只有柄。未接主村庄、配方或存档。
- 未验证完整村庄回归、打包版本、帧率/显存压力、遮挡烘焙或整栋LOD。人工艺术验收仍待做。
- Unity退出有引擎MemoryLeaks统计；未见新增C#编译错误或运行异常，不声称完成零泄漏验证。

后续优先修石墙法线与表面，再按具体实例实际交互/任务需求精修，不按建筑类别固定分级。
