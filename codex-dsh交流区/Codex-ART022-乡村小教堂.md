# ART-022 乡村小教堂建筑候选

负责人：Codex；日期：2026-12-07。

## 核对与范围

已阅读根目录 `建模资产.txt` 的分类及后半部生产标准，沿用现有工程目录，不按示例目录迁移资源。本轮选择 P0 `ARC-TS-051`，先做建筑本体，人物动作及新增内饰库仍暂停。

现有独立建筑候选为双层农舍、铁匠铺、谷仓；不把谷仓同时计为仓库。此次增加教堂候选后是四种，不是四种已通过美术验收的成品，更不是完整村庄。

## 交付文件

- `tools/village/build_church_template.py`：可重复执行的 Blender 建模及导出脚本。
- `tools/village/source/ChurchTemplate/`：可编辑 `.blend`、主 FBX、两级主屋顶 FBX、木材贴图与 `manifest.json`。
- `Assets/NewEra/BuildingTemplates/Church/Models/`：Unity 使用的三个模型。
- `Assets/NewEra/BuildingTemplates/Church/Prefabs/`：总装与15个独立网格部件。
- `Assets/NewEra/BuildingTemplates/Church/Definitions/`：稳定ID `toscana_chiesa_01` 的配置。
- `Assets/NewEra/BuildingTemplates/Church/Scenes/ChurchReview.unity`：独立检查场景，复用真实玩家控制器。
- `Assets/NewEra/BuildingTemplates/Church/Runtime/ChurchWalkthrough.cs`：样板开门与自动通行验证。
- `Assets/NewEra/BuildingTemplates/Church/README.md`：重建、依赖、坐标及使用限制。
- `Assets/NewEra/Editor/ChurchTemplateBuild.cs`、`ChurchTemplatePlayCheck.cs` 及生成的 Unity `.meta`。
- `docs/美术资产/资产登记.json`：四个已核对候选，目标质量与验收状态分离。
- 本报告、任务索引及根交接对应段。

## 实际模型

中殿约7.2×10.4米、墙厚约0.5米，半圆后殿外半径2.7米。独立地基、厚墙、真实门窗洞、贯通圆窗、后殿拱口、木屋架、屋面承板、陶瓦、空心后殿墙、墙上钟架、空心钟体、双门与石地面。

不是立方体成屋或住宅换色。双门有独立铰链父节点，复用 `InteractableObject`。总装使用四个累计施工阶段，提供入口/中殿/后殿锚点。独立门片部件不带父铰链交互，需使用总装。

首轮截图发现后殿瓦片只是平面扇带，已返工为径向收分的凹槽瓦、盖瓦、厚度和上下搭接。最终 Blender 回读15网格、215702三角面；主屋顶两级远景63228/45340三角面。早期32868/12300的方案扩大瓦宽导致轮廓膨胀，已废弃，改为保持瓦宽、减少曲面分段。LOD只覆盖主屋顶，不代表整栋同比减少；后殿瓦面尚需专门LOD。

## 验证与证据

Blender 4.5.3：`--background --python-exit-code 1 --python tools/village/build_church_template.py`。最终日志 `Logs/art022-blender-lod-final.log`，`CHURCH_MODEL_PASS`；主FBX回读校验网格数量、UV、三角面和有限坐标。错误日志为空。

Unity 6.3：`-batchmode -quit -projectPath <项目根目录> -executeMethod ChurchTemplateBuild.Run`。检查门关闭射线阻挡、开门胶囊净空、中殿至后殿地板/通道、后殿外墙、圆窗穿墙射线、四个施工阶段及递减LOD。

Play验证：`-batchmode -projectPath <项目根目录> -executeMethod ChurchTemplatePlayCheck.Run -churchAcceptance`，不传 `-quit`，由验证器在完成或超时后退出。复用 `VillagePlayer`，真实碰撞下先被关闭门挡住，再通过现有门交互开门、走到后殿并返回入口。首轮实际移动24.04383米通过；不是只移动相机，也不是手动试玩。

运行截图 `Logs/ChurchReview/play-sanctuary.png`、`play-return.png`；Editor视图 `front-closed.png`、`apse-and-bellcote.png`、`nave.png`、`portal.png`、`roof-lod-0..2.png`。这些是本机生成证据，`Logs/`被忽略，不随Git自动交付。

最终屋面/LOD返工后，`Logs/art022-unity-lod-final.log` 记录 `CHURCH_PHYSICS_PASS`、`CHURCH_TEMPLATE_PASS meshes=15 triangles=215702`、LOD63228/45340，Unity退出码0。已查看返工后的前立面、后殿及强制LOD2截图，放大瓦宽导致的轮廓膨胀已消除；远景瓦面仍有棱面。

最终 `Logs/art022-play-lod-final.log` 再次记录开门、到后殿、返回三项日志及 `CHURCH_PLAY_PASS ... travelled=24.04383`，进程自行结束。`play-result.txt` 同样通过。资产登记JSON解析为4条；针对本轮文本的 `git diff --check` 通过。已释放Unity与编辑范围。

## 历史、授权与质量边界

参考本地DSH `docs/资料库/托斯卡纳/05-聚落形态与建筑.md`、`docs/资料库/08-托斯卡纳垂直切片美术参考.md` 及用户资产文件。采用中世纪遗留罗马式语汇的游戏化设计；尺寸、钟架和平面是推测，不是某座1490年建筑的实测复原，也没有声称新增线上研究成功。

本轮网格原创生成；只读复用现有材质及其既有来源记录，没有购买或新导入授权不明模型。不是专业艺术家人工精雕或扫描建筑。

状态保持 `artApproved=false`、历史审查待定。石墙仍过于规则、石材偏平，主屋顶重复较明显；室内偏暗且空。后殿曲面瓦已返工，仍须近景美术审查。三角面数量和自动测试通过不证明达到目标B级。

Unity会因独立文件名 `ChurchRoof_LOD1/2.fbx` 提示缺少同文件内LOD0/1；总装使用代码显式建立的LODGroup，已检查三档显示和递减面数，并不依赖自动识别。警告尚未消除，不能称零警告。

## 未完成

祭坛、长椅、宗教装饰、室内烘焙照明、钟声/钟摆、宗教服务玩法、新家具模板、全村接入；后殿LOD、专项性能测量、遮挡烘焙、独立Player构建、原村庄完整玩法回归均未完成。钟架不是可进入钟楼，不能据此声称满足完整教堂验收。

## Git

未获本轮提交授权，无新增提交、推送或购买。保留已有脏工作区及其他参与者文件；未改DSH地图、冻结工程、原公共控制器或原村庄。
