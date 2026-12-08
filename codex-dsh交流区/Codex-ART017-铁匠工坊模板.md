# ART-017 首栋生产建筑模板：托斯卡纳铁匠工坊

负责人 Codex，2026-12-07。用户要求按照构思开始建筑模板建模并提高标准。本轮交付一栋结构不同于农舍的工坊候选，不将其包装成商业级成品。

## 构思对应

- 实际重读 `v1构思.txt`、`GPT2的构思.txt` 的建筑社会功能/模块组装段，`修订.txt` 的生产建筑模板/配方/分阶段建造段，以及 DSH `08-托斯卡纳垂直切片美术参考.md`、`托斯卡纳/05-聚落形态与建筑.md`。
- 原始构思中的方块占位建议不适用于用户现在要求的模型质量。未回退引擎或扩大地图。
- 半开放石木工坊，7.2 × 5.1 m 基础、0.45 m 外墙、30% 屋坡。尺寸及布局是设计推测；DSH 英伦炉膛参考不能变成托斯卡纳实测证据。没有声称这是具体历史工坊复原。

## 前后对比

之前只有独立住宅样件，本轮没有把住宅改色复制成铁匠铺。新增半开放工坊及独立生产设备，具有真实厚墙、连续砂浆芯、独立石块轮廓、木屋架、弧形搭接陶瓦及实厚瓦片、穿屋面烟道开口、空心烟罩和水槽。

从纯模型推进到带稳定 ID 的模板配置、五个施工阶段、共享材质、18 个可独立重组的构件 Prefab 和工作锚点。阶段只控制显示/碰撞，不等于建造配方玩法已经完成。

## 建筑与构件清单

1. 基础地坪。
2. 厚石墙及连续砂浆芯。
3. 独立柱脚。
4. 带斜撑的木框架及屋架。
5. 木屋面承板，烟道处留洞。
6. 锥度弧瓦、搭接层和屋脊瓦。
7. 有凹陷炉盆的炉台。
8. 空心集烟罩。
9. 四壁开放烟道及通风帽。
10. 几何折褶皮革风箱。
11. 风箱木叶、支架、紧固件和缝边。
12. 铁砧木墩。
13. 锻造块砧及渐缩单侧尖角。
14. 厚壁空心水槽。
15. 木工作台及挂具板。
16. 锤子、夹钳和挂钩。
17. 多面炭块。
18. 烟道屋面收口石。

木梁和板材的棱柱截面属于真实构件几何表达；没有调用 Unity Primitive 拼建筑。风箱/烟罩/铁砧/瓦片等为轮廓网格或截面网格，不是整块 Cube 替代。微观皮革贴图是函数生成，不是高模烘焙。几何与贴图仍存在明显质量缺口。

## 文件列表

- 新增 `tools/village/build_smithy_template.py`。
- 新增 `tools/village/source/SmithyTemplate/`：blend、FBX、front/rear/workbay 三张 Blender 图、木材/皮革贴图及 manifest。
- 新增 `Assets/NewEra/BuildingTemplates/Runtime/BuildingTemplateDefinition.cs`、`BuildingTemplateInstance.cs`、`SmithyWalkthrough.cs`。
- 新增 `Assets/NewEra/BuildingTemplates/Models/`、`Materials/`、`Prefabs/Parts/`、`Definitions/`、`Scenes/SmithyReview.unity`、README 及 meta。
- 新增 `Assets/NewEra/Editor/SmithyTemplateBuild.cs`、`SmithyTemplatePlayCheck.cs` 及 meta。
- 本报告、任务索引、根交接。
- 未修改现有村庄/农舍、玩家公共源码、DSH 地图、冻结 Godot 工程或构建设置。

## 实测

- Blender：`blender.exe -b --python-exit-code 1 --python tools/village/build_smithy_template.py`，最终 `Logs/art017-blender-materials.log` 退出 0。
- 空场景回读 FBX：18 Mesh、89632 三角面，UV、全三角面和有限坐标检查通过。
- Unity：`-executeMethod SmithyTemplateBuild.Run -quit`，最终 `Logs/art017-unity-materials.log` 退出 0，无新增编译错误。
- Unity 导入后 89322 三角面，较 FBX 原始统计少 310；引擎导入清理后的实际数量单独记录，不混写成一致。
- 18 个构件 Prefab、5 个累计施工组、7 个锚点。各阶段显示状态实际断言通过。
- 工作锚点胶囊空间、后墙碰撞、水槽空腔射线和烟道下行空通道检查通过。
- Unity Play Mode：`-executeMethod SmithyTemplatePlayCheck.Run -smithyAcceptance`，最终 `Logs/art017-play-materials.log` 退出 0，`Logs/SmithyReview/play-result.txt` 为 PASS。
- 真正 VillagePlayer 通过入口→炉旁→风箱→工作台→绕行通道→铁砧→水槽→铁砧→出口路线；未通过瞬移伪造路线。
- 已看 Unity 总览、工位、炉台近景，Blender 总览/工位图。生成 9 张 Unity 检查图（四视角、五阶段），路径 `Logs/SmithyReview/`；这是编辑器相机渲染，不冒称 Play Mode 截图。

## 实际返工

- 修烟罩增厚后未三角化导致回读断言失败。
- 修 C# Time 与项目 NewEra.Time 命名空间冲突。
- 修工作台到铁砧的直线路线撞水槽，增加实际绕行点。
- 修承板穿出瓦层，补烟道真开口与收口。
- 改风箱硬八边轮廓为连续曲线截面、增加几何折褶和缝边；改掉尖锥状炭块。
- 区分墙体毛石与地坪/炉台石构件材质，避免整栋铺同一碎石纹理。

## 未完成与质量门槛

`artApproved=false`，不批准批量复制。当前明显问题包括：墙体规则水平缝、纹理内石缝与几何块缝不完全一致；木材局部亮度和老化过于统一；烟罩缺少烟熏层次；炉台和地坪仍偏平整；风箱折褶虽为几何但缺少真实皮革受力、材质深度和动作；屋面缺少正式 LOD。炉火、烟、水未制作。

未完成：配方学习/消耗材料/自由放置/施工存档；NPC 工作与制作交易；风箱机械动画；其他建筑类型；专业美术验收；Player 构建和全村玩法回归；GPU/批次/内存性能采样；Occlusion/远距 LOD/简化碰撞。

材质依赖现有 `Assets/NewEra/ArtStudy/`，已在 README 明示，未冒称为完全自包含资产包。18 个构件保留建筑坐标注册，不是网格吸附式门窗墙片库。

## Git

未提交、未推送、无新增提交记录；遵循共享约定保留已有修改和 README 删除。无购买、无新的受限商店资源。最终引擎进程退出，范围释放。
