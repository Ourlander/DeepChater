# ART-018 建筑外壳优先

负责人 Codex，2026-12-07。按用户要求：先建筑模板，再内饰细节模板。本轮完成外壳拆分与局部改进，不宣称建筑模板美术完成。

## 实际修改

- 原先只交付带设备总装；现在另有 `Assets/NewEra/BuildingTemplates/Prefabs/ToscanaFucina01_Shell.prefab`，无设备、无职业锚点，保留基础、厚墙、屋架、承板、瓦顶、烟囱和碰撞。
- 原带设备总装保留；另存 Equipment Prefab，未新增家具、器皿或设备模型。该组不是已验收内饰模板库。
- 烟囱归入屋顶施工阶段，避免空建筑拆分后留下漏雨开口而无烟道。
- 石墙去除“真实石块外轮廓 + 内部贴图砖缝”的双重结构，使用原创无砖缝石面；调整石块长宽、灰缝和边缘倒角。仍存在规则横向分层和部分异常亮边。
- 正面木榫从竖向短柱改成穿过柱面的横向榫；减小木材倒角。未增加无用途装饰。
- 新增结构化瓦顶 LOD1/LOD2，维持烟道避让与曲面檐口；Unity LODGroup 接入。总装瓦顶去掉高面数 MeshCollider，承板继续参与碰撞。

## 文件范围

- 修改 `tools/village/build_smithy_template.py`。
- 新增 `tools/village/smithy_shell.py`。
- 重新生成 `tools/village/source/SmithyTemplate/` 下 blend、主 FBX、预览、manifest；新增 Fieldstone 三张 PNG、两级屋顶 FBX、roof-lod-validation.json。
- 修改 `Assets/NewEra/Editor/SmithyTemplateBuild.cs`。
- 生成 `Assets/NewEra/BuildingTemplates/` 下模型、材质、总装/构件/外壳/设备 Prefab、定义和复审场景；修改该目录 README。
- 本报告、任务索引、根交接。未改玩家公共接口、旧村庄或 DSH 文件。

## 实测

1. Blender：`blender.exe -b --python-exit-code 1 --python tools/village/build_smithy_template.py`，退出0；主 FBX 18 Mesh / 91780 三角面，空场景回读 UV/三角化/有限坐标通过。两级屋顶回读分别8324、2372三角面。
2. Unity：`-batchmode -executeMethod SmithyTemplateBuild.Run -quit`，退出0；主资产导入后91472三角面。导入清理与 Blender 统计不同，未混用。
3. `SMITHY_SHELL_PASS independent=true equipment=false placementRotation=73`：外壳不含设备，在偏移位置旋转73度后，后墙物理检查通过。
4. 既有五级施工显示、工作位胶囊、烟道、水槽和后墙检查继续通过；LOD面数严格下降。
5. `-executeMethod SmithyTemplatePlayCheck.Run -smithyAcceptance`，退出0；实际 VillagePlayer 走过入口→炉位→风箱→工作台→通道→铁砧→水槽→铁砧→入口，`SMITHY_PLAY_PASS`。
6. 已查看 Unity `shell-only.png`、`shell-masonry.png`、`roof-lod-2.png`，不是只检查文件存在。截图为编辑器渲染；Play结果是独立实际运行验证，不能互相替代。

日志 `Logs/art018-blender.log`、`Logs/art018-unity.log`、`Logs/art018-play.log`；截图 `Logs/SmithyReview/`。Unity许可证刷新出现 access token 提示，但编译/场景生成/运行均实际成功，未将此提示掩饰为零日志异常。

## 尚未达标

- 石面依然偏均一、墙体规则横向分层明显，瓦色单一，烟囱收口粗糙，部分边缘有亮线。没有达到用户要求的高水平美术模板，`artApproved=false` 保留。
- 石材程序纹理不是扫描或专业雕刻烘焙；Unity石面粗糙度采用常数，生成的粗糙度图只在 Blender 连接。
- LOD减少仅针对瓦顶，非整屋同比减少；未做遮挡烘焙、专项性能测量、全村回归或独立 Player 构建。
- Parts 中构件依旧为建筑坐标注册，不是任意拼装接口；单独屋瓦 Parts 资产仍保留原 MeshCollider，总装与独立外壳已去掉该碰撞，后续统一策略前不应把 Parts 当最终性能资产。
- 住宅、教堂、酒馆等模板尚未全部完成；未开始新内饰模板阶段。

未购买、提交或推送。Unity/Blender 已退出，编辑范围释放。
