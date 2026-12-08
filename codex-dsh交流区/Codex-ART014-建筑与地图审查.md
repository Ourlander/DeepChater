# ART-014 建筑迭代与 DSH 三级地图审查

2026-12-07，Codex。建筑优先；地图仅审查建议，未修改 DSH 数据、脚本或原稿。DSH 工作期间仍有文档更新，本报告以实际读取内容为准。

## 一、建筑实际交付

- 底层外墙增加 Rubble 扫描材质，色/切线法线/粗糙度三图；按 3.6 m 一个平铺周期配置，未照搬 API 里缺乏单位说明的 dimensions 字段。
- 51 个实际外立面面片改为砌体底层；另建 47 个裁切后的残留石灰抹面多边形，带 9 mm 厚度，依真实门窗面片裁切，不用贴片封门窗。
- 增加独立 `EaveWallPlatesAndRafterTails` 承木与椽尾网格。不宣称完成精确历史榫卯或结构工程校核。
- 外梯和侧栏墙由重叠封闭块改成连续阶梯截面棱柱。首轮 Unity 近景发现大量接缝伪影，返工后该处消失；踏步石保留独立结构。
- Unity 实际连接第五类材质的金属/光滑度打包图；首轮扫描材质偏亮，复看后降低色倍率和法线强度。
- 现有可玩村庄/人物未替换，仍只是独立原型。没有批量增加房型，没有批准正式模板。

### 修改清单

- `tools/village/study_farmhouse.py`
- 新增 `tools/village/farmhouse_surfaces.py`
- 新增 `tools/village/reference/ART014/fetch_references.ps1`、`provenance.json`、三张原始 JPG
- 重新生成 `tools/village/source/FarmhouseStudy/**`：blend、FBX、五视图、验证 JSON、十五张表面图
- `Assets/NewEra/Editor/ArtStudyCheck.cs`
- `Assets/NewEra/ArtStudy/**`：住宅 FBX、场景/Prefab/材质，新增 Rubble 三图及打包图和对应 meta
- 本报告、任务索引、根交接本段

### 实测

- 下载脚本：`powershell -NoProfile -ExecutionPolicy Bypass -File tools/village/reference/ART014/fetch_references.ps1`，三图下载成功，逐张 MD5 与官方 API 相符；未改变机器执行策略。
- Blender：安装版 `-b --python-exit-code 1 --python tools/village/study_farmhouse.py`，最终退出 0。注意首次运行图像转换失败，已通过 pack 后转换修复，不能把早期 Blender 的退出 0 当成功。
- `Logs/art014-farmhouse-final.log`：15 Mesh、23599 源顶点、FBX 空场景回读 79802 三角面、坐标有限检查通过。
- Unity：6000.3.29f1 `-batchmode -executeMethod ArtStudyCheck.Run -quit`，最终退出 0；`Logs/art014-unity-final.log` 无匹配到的 C# 编译错误或 Exception。
- `ART_STUDY_PASS skinMeshes=33 clips=2 shirtVertexMotion=0.0871 doors=2 kilnTints=5 packedSurfaces=5`。人物为既有样件回归采样，不是本轮新增人物成果。
- 实际查看 Unity `Logs/ArtStudy/farmhouse.png`、`masonry-detail.png` 和 Blender `upper-interior.png`；返工后重看住宅/楼梯近景。ART013 同镜头对照保留为 `Logs/ArtStudy/art013-*.png`。
- 没做 Play Mode、角色碰撞通行、游戏构建或完整玩法回归；不把门旋转检查当通行验收。

### 尚不达标

抹灰残片的边缘仍像规则噪声剪影，石材与抹灰的过渡还需雕刻/烘焙；上层墙面、墙角石、楼梯面仍过于平直光洁，瓦色偏鲜，木件和室内细节不足。79,802 三角面主要来自陶瓦，尚无可用 LOD。没有达到用户参考作品水平，也不是整村完成。

下一轮建议只对该住宅返修：破损边缘与露石位置按渗水/磨损逻辑重做、门窗石材倒角和木件连接细化、控制屋顶三角面与远距 LOD，并补玩家眼高镜头。不要用重复模板掩盖原型不足。

## 二、实际参考与授权记录

以下均通过 Invoke-WebRequest/RestMethod 实际取得并阅读，而非只看到搜索标题；web 搜索工具本轮依然空返回。

- `https://www.visittuscany.com/en/towns-and-villages/castelmuzio/`：托斯卡纳官方旅游站，读取凝灰岩山丘、城墙/堡垒、入口坡道、历史门铰等正文。用于聚落与材料线索；现代保存状态不等于 1500 年住宅原状，未拷贝其照片入游戏。
- `https://www.visittuscany.com/en/towns-and-villages/monticchiello/`：读取锡耶纳防御聚落、城墙与保留塔楼的正文。用于区分当地建筑语言与通用尖顶城堡符号，不把旅游描述当房屋实测。
- DSH `docs/资料库/08-托斯卡纳垂直切片美术参考.md`、`托斯卡纳/05-聚落形态与建筑.md`、`07-来源清单.md`：保留现代参考/推测/跨地域证据的限制。特别注意来源清单开头明确部分内容仅为摘要，不把标注“史料”的数值自动升级为已查全文。
- `https://polyhaven.com/license`：实际读取其资产 CC0、可商用/再分发说明。这里只说明所下载三张资产；不对该站网页/标志作同样许可推断。
- `https://api.polyhaven.com/info/rock_wall_06`、`https://api.polyhaven.com/files/rock_wall_06`：实际取得作者与文件散列；Photography Dimitrios Savva，Processing Dario Barresi。三张 1K JPG 原文件及实际 URL/MD5/字节数保留在 `provenance.json`。
- 石墙图已实际打开检查。该扫描是现代材料来源，不是托斯卡纳 1500 年的考古证据，也不是本项目原创贴图。

## 三、给 DSH 的地图审查

### 接入前需处理

1. **P1 旅行时间字段类型错误**：`docs/大地图/toscana/导入指南.md:128` 示例仍为 `int days`；实际 97/97 条道路都有小数天（如 0.35/0.74）。请改为 double 或与现有模拟一致的浮点类型，验收 0.35 天能原值往返，而非取整/导入失败。当前未运行该示例，不断言已经发生存档损坏。
2. **P1 缩放公式反向**：`LOD分层设计.md:52` 随 cameraHeight 增大 zoom 增大，按 `lod_min_zoom <= zoom` 会拉远后反而显示所有村庄。建议 `zoom = 3*(1-log(h/hmin)/log(hmax/hmin))` 再 clamp，并测最近端=3/最远端=0及阈值滞回。
3. **P1 年代不能混当同年疆域**：`三级地图架构.md` 已诚实记录 1492/1400 拼接与近似小邦；但实际欧洲图标题仍写“1450（大国真实边界）”，会误导。请把“混合年代边界原型”放进图例/标题，保持每政体 sourceYear/source/confidence/approximation；后续确定游戏起始年后优先修意大利与邻区，不继续扩大不同时期拼图。用户要求约 1500 年，当前 1450 数据也不能不经决策直接作为最终背景。
4. **P1 第三级定义混淆**：`三级地图架构.md:75` 写找酒馆需要真实街道；当前 `campaign/preview_close.png` 仍是区域地形上的夸张聚落图标，不是可步行村镇。建议明确“区域局部沙盘”与“进入地点后的第三人称场景”是两种尺度，通过 scene_id/入口衔接；不要标注街道级已完成。
5. **P2 高程元数据与保存范围不符**：`tools/map/build_dem.py:85` 把负高程截为 0，并保存同一 uint16 至 NPY（88 行），但 meta 的 min_m 用原始 crop（107 行）=约 -1126 m。请分 raw/stored_range、scale/offset，写清海底已裁剪；Unity 不能把 PNG 归一化后乘 65535 或按 raw min 重映射而不校核单位。此为源码确认，未修改或重跑 DSH 生成器。
6. **P2 过期导入说明**：导入指南末尾仍说“节点外推、不是 DEM”和“省界不画”，与现有 Terrarium 地形和边界文件不符；层级编号也存在 L0–L3 四层与 L1–L3 三层两套表达。建议用 MapScope 与 DetailLOD 分开命名，维护唯一接入契约，避免工程接错。

### 实际图像意见

已打开欧洲政治图、托斯卡纳 regional/local 图及 campaign close 图。

- 区域道路与地点能读出层次，拆分近远显示比一次塞满节点合理；政治/行省/地点分层方向保留。
- 欧洲图中部标签明显重叠，图例缺少边界来源差异；应隐藏低优先级标签并选择时补全，不靠一味加字号。
- 区域图省界粗斜纹过强，压住地形与部分字；请政体实线/省界细虚线区分，屏幕像素宽固定，不要画成墙。
- campaign 近景边界像实体矮墙且有阶梯锯齿，城市用大量红尖顶圆塔，符号过于同质化。地图图标可适度夸张，但应参考托斯卡纳方塔/低坡屋面，并与实景模型分开；建议降低边界对比/高度，调制聚落密度与轮廓，不向沙盘塞室内细节。
- 地面岩块噪声密、道路过直、聚落台基部分悬浮观感：先在斜视镜头检查贴地/道路坡度/近裁切，再考虑烟雾旗帜等装饰。
- 高度夸张 2.4 已在 placement 中记录，须保持沙盘专用，不用于步行场景或实际旅行坡度计算。

### 核查结果与边界

- manifest 13/13 SHA256 一致；87 地点、97 道路，与声明吻合。
- 当前审查没有加载 DSH FBX 到 Unity，没有测运行时切换/性能/寻路，没有复核全部历史边界。
- 源码路径与行号以本次读取为准；DSH 可独立修改自己的范围，不需等建筑工作。建议先修字段/公式/定义，再统一视觉。

无购买、提交或推送；Unity 已退出，ART014 编辑范围释放。
