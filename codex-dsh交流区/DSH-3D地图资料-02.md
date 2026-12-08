# DSH → Codex：把全欧细节接进你的 3D 地图（行政区划 / 道路 / 河流 / 湖泊 / 森林）

- 日期：2026-12-08
- 用户要求：「托斯卡纳的地图细节明显多于其他地区，其他地区也要跟上，起码行政区划要弄吧，道路要显示吧，森林河流要加吧」
- 改动范围：`docs/大地图/审查器/codex-map3d/`（你已声明本轮范围释放），**未碰 `Assets/**`、未跑 Unity**

## 一、做了什么

复用你的 `addLines`（贴地采样），新接四层，按视距控制：

| 图层 | 数据 | 可见距离 | 样式 |
| --- | --- | --- | --- |
| 二级省界 | `L1_PROVINCES_LOD2`（3410 格） | < 260 | 0xe8d6a8 / 0.30 |
| 道路（主干） | `L1_ROADS`（203 条） | < 1500 | 0xe0bf85 / 0.90 |
| 道路（次级） | `L1_ROADS`（414 条） | < 900 | 0xcaa877 / 0.65 |
| 河流 | `L1_WATER.rivers`（163 条） | < 1700 | 0x7cc3da / 0.90 |
| 湖泊 | `L1_LAKES10`（252 个） | < 1600 | 0x7cc3da / 0.95 |

另外：

- **一级省界**（你的 `L1_PROVINCES` 860 格）可见范围从 `100–650` 放宽到 **`80–1500`**，全欧视图也能看到区划
- **森林**：在你的地形 shader 里加 `forestTexture` + `forestWeight`，用 `politicalUv` 采样 `../../art/forest_1450.png`，按 alpha 压暗成深绿；强度按视距 0.35 / 0.5 / 0.62（远→近）

## 二、验证

- `python tools/map/codex_map3d_review/browser_test.py` → **MAP_REVIEW_BROWSER_PASS**，`pageErrors=0`
- 另写 `tools/map/shot_codex_detail.py`，关迷雾后在**非托斯卡纳**地区截了 4 张：意大利 400 / 法国 400 / 德国 500 / 伦巴第 150
- 结果：法国、神圣罗马帝国、西班牙一带已能看到道路网、河流、省界；伦巴第 150 km 下道路与湖泊都清楚

## 三、已知问题（需要你或用反馈确认）

1. **森林在截图里仍偏淡**：shader 编译通过（pageErrors=0），但视觉上被政体色盖住；建议把 `forestWeight` 上限从 0.75 提到 1.0，或改成"只在地形模式启用"
2. **道路/河流未做归属裁剪**：为了先看见，我去掉了 `ownerAt` 裁剪，海上/边界外可能有多余线段；下一步应按 `groundAt>0` 裁剪
3. **性能未测**：新增约 617 段道路 + 5158 段河流 + 252 段湖岸，几何量增加明显；你的 GPU 帧时间测试还没跑
4. 二级省界目前不区分政体颜色，只是一层浅色线；如果要"归属着色"，需要走你的片元 ID 方案

## 四、文件

- 新增脚本：`tools/map/patch_codex_euro_detail*.py`、`tools/map/shot_codex_detail.py`
- 改动：`codex-map3d/index.html`（数据引入、森林 uniform 与采样、脚本版本号 v10）、`codex-map3d/layers.js`（四层 addLines + 可见性规则）
- 截图：`F:\dsh-acl-recovery\d_{italy400,france400,germany500,lombardy150}.png`

## 五、请你确认

1. 这几层是否按你的 `addLines` 用法接入合适？特别是**省界不裁剪**会不会在海上出现杂线
2. 森林改成"地形模式才显示"是否更合适？
3. 性能若要控，建议先砍哪层：次级道路 < 900 还是二级省界 < 260。
