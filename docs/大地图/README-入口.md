# 大地图入口（2026-12-09 起）

## 当前基线：MAP-023 RC2

```
docs/大地图/审查器/map023/index.html
```

打开方式（需要本地服务器，不能双击）：

```
python -m http.server 8765
```

访问：`http://127.0.0.1:8765/docs/大地图/审查器/map023/index.html`

- `?view=game`：精简游戏预览
- 16 个预设镜头（欧洲/意大利/挪威/多瑙河/地中海/高加索/阿尔卑斯/湖区/加尔达/海岸/托斯卡纳/佛兰德斯/佛罗伦萨/接缝/罗马/布鲁塞尔）
- 4 种模式：自然地形 / 国家（旧底稿）/ 行政规划 / 实测控制点

### 来源与状态

| 项 | 说明 |
| --- | --- |
| 来源 | 外援交付 `外援开发/DeepChater_MAP023_RC2_CompleteMap.zip` |
| 收编日期 | 2026-12-09 |
| 复核报告 | `codex-dsh交流区/DSH-MAP023-RC2-复核.md` |
| 实测 | Edge + WebGL2：0 pageErrors、0 404、16 镜头、4 模式切换有效、near/*.i16 按需加载 |
| 规模 | 托斯卡纳 120 km：352,096 三角面 / 45 聚落 / 9,465 树；佛罗伦萨 35 km：503,616 三角面 / 27 聚落 |
| 数据性质 | 地形高程真实（原包 DEM），政体边界近似，**行政区划为算法规划区，不是历史领地**，聚落占地半径为美术参数 |

### 待办（来自复核）

1. 真机 GPU 验收：帧率、显存、"精细缓存 0/24"计数口径
2. 远景构图仍为"海上梯形"，需铺满视口
3. 近景行政色过浓，可加"仅描边"选项
4. 森林为重复色块，需要尺度变化
5. 地名在托斯卡纳中部仍有轻度重叠

## 历史版本（保留，不再更新）

| 目录 | 说明 |
| --- | --- |
| `docs/大地图/审查器/codex-map3d/` | Codex 原型 + DSH 卫星贴图分支（意大利 70 m/px、拉齐奥 32 m/px、法国 overlay） |
| `docs/大地图/审查器/index.html` | 2D 审查器（单画布、省格 LOD、四模式） |
| `docs/大地图/审查器/map3d.html` | DSH 早期 3D 原型 |

### codex-map3d 的卫星贴图仍可复用

如果后续要把 RC2 的远景换成更清晰的地表：
- `codex-map3d/drape_europe.jpg`（8192×5120）
- `codex-map3d/drape_italy.jpg`（2048×2151，约 70 m/px）
- `codex-map3d/drape_lazio.jpg`、`drape_flanders.jpg`、`drape_france.jpg`
- 生成脚本：`tools/map/build_tile_drapes.py`、`build_satellite_region.py`

## 交付包

`交付/新纪元-地图包-20261208.zip` 对应的是旧基线（codex-map3d），新基线尚未重新打包。
