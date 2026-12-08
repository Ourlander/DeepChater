# ART-019 砌体与屋面返工

2026-12-07，Codex。继续建筑本体，不扩内饰，不改旧村庄、人物、地图或公共接口。

## 实际改动

- 墙体从轻微扰动长方体改为八边削角轮廓石块、错落竖缝与小幅高差；长墙/侧墙分别按局部轴排布，保留连续砂浆核心。
- 首轮发现接缝过黑、面数膨胀，已缩小砂浆退距和削角、移除重复倒角细分。没有用增加几何体数量作为质量依据。
- 石块与瓦顶各增加五个共享色调材质，复用贴图。瓦顶按列一致分色，LOD0/1/2采用同一分组规则；增加了材质批次成本，未进行 draw-call 专项测量。
- 烟囱收口从水平块体改为顺屋面坡度的封闭网格。近景发现烟囱侧面三角亮线，去除相交部位倒角并替换无砖缝石面后，最终截图中已消失。
- 独立屋瓦 Parts 与总装统一不创建瓦片 MeshCollider；承板保留碰撞。原设备、室内布置和通行路线不变。

## 文件

- `tools/village/build_smithy_template.py`
- `tools/village/smithy_shell.py`
- `tools/village/source/SmithyTemplate/`：重新生成 Blender、主 FBX、LOD FBX、预览、纹理及 manifest。
- `Assets/NewEra/Editor/SmithyTemplateBuild.cs`
- `Assets/NewEra/BuildingTemplates/`：生成模型、色调材质、Prefab、定义和场景；README 更新。
- 本报告、任务索引、根交接。

## 实测

- Blender 命令：`blender.exe -b --python-exit-code 1 --python tools/village/build_smithy_template.py`，最终退出0；18 Mesh / 77172三角面，空场景回读 UV/有限坐标/三角化通过。日志 `Logs/art019-blender-final.log`。
- Unity 命令：`-batchmode -executeMethod SmithyTemplateBuild.Run -quit`，退出0；主模型导入76868三角面（与 Blender 分开记录）。日志 `Logs/art019-unity-final.log`。
- `SMITHY_SURFACE_PASS kilnTones=5 tilePartCollider=false`，五色材质和屋瓦独立构件碰撞策略检查通过。
- 屋瓦 LOD1/2 仍为8324/2372三角面；外壳无设备、偏移旋转73度后的后墙碰撞、五级施工显示、工作点胶囊、水槽空腔、烟道和后墙检查通过。
- Unity Play：`-executeMethod SmithyTemplatePlayCheck.Run -smithyAcceptance`，退出0；真实 VillagePlayer 九段路线通过，`SMITHY_PLAY_PASS completed actual player route`。日志 `Logs/art019-play.log`。
- 已查看首轮和最终 `Logs/SmithyReview/shell-masonry.png`、`chimney-collar.png`，及首轮 `shell-only.png`。截图为 Editor 渲染，不声称 Play 游戏截图或专业美术验收。

## 仍未完成

- 石面依然偏平、云状纹理不够真实；砌体仍有横向分层规律。削角轮廓只是局部改善，远非专业雕刻/烘焙资产。
- 屋瓦棱面明显，色差改善有限；烟囱收口仍偏粗，细部缺少可信风化。近距离材质/法线与屋面节点继续优先。
- 未实际测量帧率/内存/批次，未全村回归、未独立 Player 构建；无新增玩法或内饰模板。
- 住宅/教堂/酒馆等尚未全部完成，本资产 `artApproved=false`。不应依据日志通过而批量铺村。

Unity/Blender已退出；范围释放。未购买、提交或推送。
