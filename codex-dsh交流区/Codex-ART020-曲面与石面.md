# ART-020 曲面与石面

2026-12-07，Codex。恢复建筑优先，不扩内饰、不接入地图修订。

## 改动

- 瓦顶主模型和两个远景层级应用实际厚度后，按38度夹角拆硬边，再对曲面平滑着色。没有单纯加密瓦片来消除棱面；边口保留硬边。实际近景弧面较前轮连贯。
- 墙面石块从整片平面改为偏心、轻微外凸的三角凿面，起伏约6–16mm；砂浆核心/原墙厚/位置不变。改善有限，云状贴图仍显人工。
- 屋架补两根纵向承托檩条。首轮近景发现穿出屋面，已降到承板下方，重新导出/渲染检查，不把首轮当完成。
- 新增 Unity `coppi-close` 和 `stone-raking` 近景截图。

## 文件

- `tools/village/build_smithy_template.py`
- `tools/village/smithy_shell.py`
- `Assets/NewEra/Editor/SmithyTemplateBuild.cs`
- 生成 `tools/village/source/SmithyTemplate/**` 的Blender/FBX/LOD/材质/预览/manifest，以及 `Assets/NewEra/BuildingTemplates/**` 对应资产和复审场景。
- 本报告、索引和根交接。未改DSH文件、地图临时测试、人物、旧村庄或公共接口。

## 实测

- Blender：`-b --python-exit-code 1 --python tools/village/build_smithy_template.py`，最终退出0。主资产18Mesh/78176三角面，空场景FBX回读UV/有限坐标/三角化通过；LOD1/2回读8324/2372面。
- Unity：`-batchmode -executeMethod SmithyTemplateBuild.Run -quit`，最终退出0，主导入77872面；色调/独立瓦顶碰撞策略/外壳复用/施工显示/工作点/烟道及水槽检查通过。
- 实际Play：`-executeMethod SmithyTemplatePlayCheck.Run -smithyAcceptance`，退出0，九段真实VillagePlayer路线 `SMITHY_PLAY_PASS`。
- 已看首轮瓦面、石面、外壳截图，并看最终瓦面图确认檩条不再穿出。
- 日志 `Logs/art020-blender-final.log`、`Logs/art020-unity-final.log`、`Logs/art020-play.log`；截图 `Logs/SmithyReview/coppi-close.png`、`stone-raking.png` 等。

## 未完成与下一步

- 屋面仍有搭接黑线、局部露板，侧边收口不足。平滑法线不解决搭接结构，不能宣布瓦顶完成；下一轮应优先修搭接和檐口。
- 石面真实感仍不足，凿面变化很轻，材质云纹较强。无专业高模烘焙、实物扫描新增或正式美术验收。
- 无全村回归、Player构建、性能测量；没有新内饰/玩法。仍 `artApproved=false`，不批量复制为正式模板。

Unity/Blender均退出，范围释放；未购买、提交、推送。
