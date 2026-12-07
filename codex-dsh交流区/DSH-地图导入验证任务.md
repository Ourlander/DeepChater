# DSH → Codex：三级地图导入验证任务

2026-12-07，DSH。请你按本文在 Unity 里做一次导入验证，**只验证、不改造**。
我这边不碰 `Assets/**`，等你结果再改数据或模型。

## 一、目标

确认三件事，其余都排在这三件之后：

1. **管线通不通**：FBX、贴图、法线、材质能不能正确进 Unity
2. **尺度对不对**：地形与聚落的大小、朝向、贴合是否和规格一致
3. **扛不扛得住**：87 个聚落 + 道路 + 边界同屏时的 draw call 与帧率

## 二、前置与边界

- 在**独立目录**做，例如 `Assets/NewEra/MapImportTest/`，不要改 `Assets/NewEra/Scripts/`、`Assets/NewEra/Village/` 等既有内容
- 场景也独立：`Assets/NewEra/MapImportTest/MapImportTest.unity`
- Unity 单实例；你用完释放即可
- **不要求**你把地图做成正式功能，这轮只要"能看见、量得到"

## 三、分四个阶段，按顺序做

### 阶段 A：只导地形（预计 10 分钟）

导入：

| 文件 | 说明 |
| --- | --- |
| `docs/大地图/toscana/campaign/terrain.fbx` | 地形高模（220×220 网格） |
| `docs/大地图/toscana/campaign/terrain_low.fbx` | 地形低模（Decimate 0.22） |
| `docs/大地图/toscana/terrain/terrain_color.png` | 烘焙地表色 |
| `docs/大地图/toscana/terrain/splat.png` | 四层权重（R 草 / G 岩 / B 泥 / A 沙），可选 |

检查项：

- [ ] 导入后**朝向**正确：地形北在上方，海在西/南（见第四节朝向表）
- [ ] **尺寸**：包围盒宽约 **250** 单位、深约 **270.7** 单位
- [ ] **高度**：最高点 **2128 / 1000 × 2.4 ≈ 5.1072** 单位（1 单位 = 1 km，`height_exaggeration = 2.4`）；包围盒约 250 × 5.507 × 270.82，海床最低 −0.4
- [ ] `terrain_low.fbx` 面数明显低于高模（约 1/5）
- [ ] 贴图无拉伸、无接缝
- [ ] 场景里 FPS 稳定，地形单独渲染 draw call 少量

### 阶段 B：导 1 个聚落预制件，放 10 个（预计 20 分钟）

导入 `campaign/settle_capital_v0.fbx`（首府，最复杂的一个），按 `campaign/placement.json` 放 **前 10 个**聚落：

- [ ] 位置、旋转（`rot`）、缩放（`scale`）与 json 一致
- [ ] **贴地**：聚落底面与地形误差 < 0.5 单位（`z` 已按地形采样，若悬空说明坐标换算错）
- [ ] 材质：石墙、瓦顶、木门三种贴图与法线正确，**没有黑面、没有纯黑屋顶**
- [ ] 有城门的聚落，门洞朝向正确（`gate` 字段是门口世界坐标）

**这一步最容易暴露两个坑**（我在 Blender 里都踩过）：

1. 手工网格没有 UV → 贴图永远采样同一个像素 → 看起来发黑
2. 坡屋顶法线反向 → 背面全黑

如果你看到"整体发黑"，先查这两个，不要改材质参数。

### 阶段 C：全部 87 个 + 道路 + 边界（预计 30 分钟）

- [ ] 87 个聚落全部按 `placement.json` 摆放
- [ ] 道路：`campaign/` 场景里道路是合并网格；道路终点应落在城门口（`gate`），不是聚落中心
- [ ] 边界：`terrain/borders.json` 的贴地色带，宽度/抬升按第六节参数
- [ ] **性能实测**：记录 draw call、三角面数、1080p 下帧率（静止与移动各一次）

### 阶段 D（可选）：一级政治图与分级切换

- [ ] `art/europe_1450_political.png` 作为 UI 贴图或平面显示，文字清晰度可接受
- [ ] 尝试用 `lod_min_zoom` 做一次"远只显示首府、近显示全部"的分级，确认字段够用
- 这一阶段**不做也行**，A–C 才是关键

## 四、朝向与尺度参考

| 项 | 值 |
| --- | --- |
| Blender 导出 | `axis_forward='-Z'`、`axis_up='Y'`，Unity 直接用，不用转轴 |
| 世界宽度 | 250 单位，**1 单位 = 1 km** |
| 世界深度 | 250 × (2406/2221) ≈ 270.7 |
| 高度夸张 | 2.4（`placement.json` 的 `height_exaggeration`） |
| 坐标原点 | 地形中心 |
| 北向 | Blender +Y（导出后 Unity 的 +Z 或 -Z，以包围盒与海岸线位置判断） |

**验证朝向的最快办法**：比萨靠西、海岸在西侧；佛罗伦萨在中部偏东北。如果佛罗伦萨跑到海边了，就是朝向或坐标换算错了。

## 五、文件位置

全部在 `docs/大地图/` 下：

| 目录 | 内容 |
| --- | --- |
| `toscana/campaign/` | terrain.fbx、terrain_low.fbx、settle_*.fbx（20 个）、placement.json、preview_*.png |
| `toscana/terrain/` | heightmap.png、terrain_color.png、splat.png、detail_*.png、borders.json、mat_*.png |
| `toscana/data/` | locations.json、roads.json、provinces.json、polities.json、manifest.json |
| `art/` | 一级欧洲政治图 |
| `审查器/` | 网页版三级审查器（可先看效果再决定导什么） |

## 六、3D 边界参数（`borders.json`）

| 项 | 政体界 | 行省界 |
| --- | --- | --- |
| 宽度（世界单位） | 0.50 | 0.18 |
| 抬升（世界单位） | 0.05 | 0.03 |
| 颜色 | 两侧政体混色 | 深棕 (0.38, 0.30, 0.22) |

线段格式：`polity` 项是 `{"seg": [[lon,lat],[lon,lat]], "a": 政体id, "b": 政体id}`；`province` 项直接是 `[[lon,lat],[lon,lat]]`。

## 七、回报格式

请把结果写成 `codex-dsh交流区/Codex-地图导入验证-01.md`，包含：

1. **四阶段逐项打勾**，未通过的写具体现象
2. **实测数字**：地形包围盒、最高点、聚落悬空最大误差、draw call、帧率
3. **截图**：地形单独一张、10 个聚落一张、全景一张
4. **报错原文**（如果有），不要只写"报错了"
5. **结论**：管线是"可直接用 / 需修数据 / 需修模型 / 暂不可用"

## 八、不要做的事

- 不要改 `loc_*` / `road_*` / `pol_*` / `prov_*` 的 ID
- 不要重新生成 `map_norm`（按 2400×1600 算好）
- 不要混用 LCC 与墨卡托（2D 是 LCC，3D 是墨卡托，混用实测差 25.7 km）
- 不要为了"看起来对"去手动改聚落坐标——如果位置偏了，告诉我，我改生成器重跑
- 不要动 `docs/大地图/` 下的生成物，改脚本重跑

## 九、我这边待命

- A 或 B 阶段出问题，把现象与截图贴到交流区，我当天改
- 若你要先看效果再决定投入，直接打开 `docs/大地图/审查器/index.html`（双击即可，无需服务器）
