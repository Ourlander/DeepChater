# ART-004 自制住宅样板

负责人 Codex；2026-12-06。本轮已完成可运行样板，不代表全村建模或 V0.2 完成。

## 村庄当前完成度

| 部分 | 实际状态 |
| --- | --- |
| 五种住宅 | 有五种初稿；本轮仅 Residence1 做深入升级 |
| 教堂与钟楼 | 有网格/室内初稿；比例、后殿、装饰及美术质量待修 |
| 酒馆 | 有室内初稿及购买食物服务；不是最终建筑 |
| 铁匠铺 | 有棚/炉/铁砧初稿和供应木材换报酬；完整锻造玩法未做 |
| 广场、水井、入口 | 部分仍为基础几何占位，缺少成熟资产 |
| 农业与外围 | 小麦占位/通用树；葡萄园、合格橄榄/柏树、小溪未完成 |
| 人物 | 游戏仍用旧初稿；MPFB 人体样本未完成历史服装/动画/游戏替换 |

## 本轮原创建模

- 新增 `tools/village/build_residence_detail.py`，不下载成品住宅。
- 45 cm 厚围墙、110×205 cm 门洞、小窗与深窗台；尺寸为项目资料库推测参数，不声称实测复原。
- 约 30% 瓦顶坡度，独立曲面上下陶瓦、屋脊、檐口、木屋架、带通烟口烟囱。
- 独立木门叶、铰链侧原点、门板/横撑/斜撑/铁带/门把结构。
- 原创床架与织物、架脚桌、矮凳、箱子、陶罐、碗、壁架、开放炉膛与排烟罩。
- 原始合并前壳体 17257 顶点，门叶 104 顶点；导出后因 UV/法线/门倒角可能不同。未做 LOD。
- 原有 `Residence1.fbx` GUID 保留，改为壳体与门叶双物体。其他七栋 FBX 未改。
- 墙体采用统一灰泥材质；Blender 噪声仅供预览，尚未为 Unity 烘焙灰泥/织物贴图。木石纹理继续使用已记录 Poly Haven CC0。

## 代码与资源

- 新增：`tools/village/build_residence_detail.py`。
- 更新：`tools/village/source/Residence1.blend`；新增同目录 `Residence1-exterior.png`、`Residence1-interior.png`。
- 更新：`Assets/NewEra/Village/Art/Architecture/Residence1.fbx`、导入 meta、`Prefabs/Architecture/Residence1.prefab`、`Scenes/TuscanVillage.unity`。
- 更新：`Assets/NewEra/Editor/VillageBuild.cs`，区分双物体 FBX 的坐标校正；灰泥/亚麻材质映射；可动门叶使用 BoxCollider；接入现有 InteractableObject；室内补光。
- 新增：`Materials/Plaster.mat`、`Materials/Linen.mat` 及 meta。
- 更新：`InteractableObject.cs` 开关门后同步物理；`VillageSession.cs` 新增 9 项门/通行断言与住宅内外截图。
- 更新：`Art/ASSET_SOURCES.md`、任务索引、根交接与本报告。
- Unity 构建重生成既有 Prefab/动画/材质/场景可能产生序列化变动，未手工清理或覆盖其他参与者改动。

## 实测

```powershell
& 'LivingVillage/tools/local/blender-4.5.3-windows-x64/blender.exe' --background --factory-startup --python-exit-code 1 --python tools/village/build_residence_detail.py
```

- Blender 成功：`RESIDENCE_DETAIL_PASS`；源文件和内外渲染实际生成并查看。
- Unity `VillageBuild.Build -villageBuildPlayer`：`Logs/village-art004-build5.log` 中 `Build Finished, Result: Success`，退出码 0。
- 实际 Windows 玩家：1100×800、800×600 各 46 项通过；日志 `Logs/village-art004-verified.log`、`Logs/village-art004-small.log`，均有 `VILLAGE_RUNTIME_PASS`，退出码 0。
- 新检查：独立门叶碰撞、关门阻挡、交互范围、105°开门、进入、关闭、室内关门阻挡、离开、实墙阻挡。其余移动/跳跃/拾取/存读档/交易/建造回归保留。
- 实际截图 `Logs/village-art004-verified-residence.png`、`-residence-interior.png`，800×600 对应 small 文件，已查看；无此前三角面破损。
- 当前可运行 `Build/VillagePreview/NewEra.exe`。

## 排错与剩余风险

- 首次双物体导入重复应用轴校正导致房屋转倒，随后发现前后轴变化；已按实际包围盒修正并保留严格开门角度断言。
- 曾错误将开门失败解释为欧拉角问题并临时降低断言；真实原因是玩家位于背墙、交互被距离拒绝。已恢复 >95°断言并新增距离检查，不用放宽条件冒充通过。
- 整栋合并建筑的倒角导致 Unity 三角面严重破损；去掉壳体倒角，导出时明确三角化后修复。门单独小倒角保留。
- 视觉仍是样板：灰泥过均匀，瓦片颜色重复，石材纹理比例、家具布料、真实日光室内层次仍不足；未称商业品质。
- 门瞬时切换角度，不含平滑开关、夹人保护和状态存档；测试调用共用交互方法，未模拟真实键盘 E 与焦点选择。
- 部分壳体内部重合面仍需优化，未做 LOD/遮挡烘焙/长时性能测试。现代规格外推不等于历史考古验收。
- Unity Development Player 退出仍有 MemoryLeaks 汇总，未专项分析。未新增脚本异常；不声称引擎无警告。
- `git diff --check` 仍报告此前 Unity 序列化 InputManager 的空值尾空格，未为此改动共享输入配置。
- **重生成顺序**：批量 `build_architecture.py` 会覆盖 Residence1；必须之后运行 `build_residence_detail.py`，再运行 Unity 构建。
- 本轮未运行地图回归、未修改地图/DSH 时间源码。未提交、推送或购买资源。
- 运行进程已退出，Unity 占用释放。后续需继续人物历史服装制作和其余七栋建筑打磨。
