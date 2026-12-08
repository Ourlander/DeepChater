# ART-021 谷仓建筑模板

- 负责人：Codex；2026-12-07。用户授权扩展其他建筑模板，人物动作暂停。
- 依据：已阅读 `v1构思.txt` 原始基准及 `修订.txt` 生产类仓库、固定模板与施工分组；参考DSH `05-聚落形态与建筑.md` 谷仓条目及 `08-托斯卡纳垂直切片美术参考.md` 推测尺寸。
- 这些是游戏化推测，不声称复原一栋实际约1500年的谷仓。未据现代参考倒推精确史实。

## 交付

- `tools/village/build_granary_template.py`：独立Blender作者脚本，只读复用现有网格/木材/石墙工具。
- `tools/village/source/GranaryTemplate/`：可编辑blend、FBX、manifest、木材贴图。
- `Assets/NewEra/Editor/GranaryTemplateBuild.cs`：独立导入、材质配置、Prefab与场景、Editor物理/阶段测试、截图。
- `Assets/NewEra/BuildingTemplates/Granary/`：Models、Materials、13个Parts、总装Prefab、定义、GranaryReview场景、README及meta。
- 共享任务索引及根交接本任务段。未修改现有人物、地图、铁匠铺、原村庄、公共接口。

## 模型

- ID `toscana_granaio_01`，主仓6.8x8.5米、.45米厚墙，另有单侧装卸棚。13网格、158830三角面。
- 01基础台阶；02厚墙/侧通风洞；03真楔形拱券和门柱；04带高狭缝的山墙；05木桁架；06屋面承板；07陶瓦；08架高木地板；09/10弧顶双扇门；11百叶；12装卸棚木架；13棚顶陶瓦。
- 与半开放铁匠工坊相比，主体为封闭纵深仓体、拱形入口、单侧附棚，不是同一模型换色。
- 四施工阶段：Foundation/Masonry/Timber/RoofAndDoors。现有BuildingTemplateInstance复用，未新增另一套公共体系。
- 门是独立原点部件，可在Editor转动，不含运行时开门交互脚本。
- 几何屋瓦与石材、木材、陶瓦现有贴图复用；没有第三方新增受限资产。原木材许可沿用ART016记录。

## 实际验证

- Blender4.5.3实际后台生成/FBX回读，13网格、UV、三角面、有限坐标断言通过。日志 `Logs/art021-blender-final.log`，错误文件为空。
- Unity6000.3.29f1执行 `GranaryTemplateBuild.Run`，最终日志 `Logs/art021-unity-final.log`，return code 0。
- `Logs/GranaryReview/result.txt`：PASS meshes=13 triangles=158830 physics=doors,floor,aisle,wall stages=4 artApproved=false。
- Editor物理：关闭双门阻挡、开启双门净空、中央通道与地面逐点检查、侧墙碰撞、四阶段开关检查。
- 已查看首轮全景/室内/门洞，发现FBX局部轴使门水平倒下、凿面分面过强；改世界竖轴旋转与石面法线，重新Blender/Unity生成后重看全景/门洞。
- `Logs/GranaryReview/front-closed.png`、`front-open.png`、`portal.png`、`inside.png`、`loading-porch.png`、stage0-3均为Editor渲染，不是Play截图。
- 共享文档 `git diff --check` 通过，只有已有换行规范提示。

## 未完成与限制

- 不是完整仓储玩法，无存储容量/库存/配方解锁/存档接入。
- 无本模板角色Play Mode穿门测试、无内饰库扩展、无全村集成、无独立Player构建。
- 屋瓦高面数，未制作本栋LOD/遮挡烘焙/性能测量；不可直接大规模铺设。
- 石墙色彩和粗糙度层次不足、石块仍偏规整，瓦顶重复性可见；依旧 `artApproved=false`，不能替用户批准最终美术。
- 原人物动作按用户要求未动。下一步可继续酒馆或木工坊，但不能把本轮叫作所有模板已完成。
- 没有Git提交或推送，无新增购买。Unity和范围已释放。
