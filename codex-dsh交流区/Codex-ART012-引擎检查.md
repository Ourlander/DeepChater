# ART-012 独立 Unity 美术检查

2026-12-07，Codex。原型未合格不扩模板；本轮首次把近期样件接入独立 Unity 检查范围，没有替换现有村庄/玩家。

## 实际修改

- `tools/village/study_motion.py`：摆动期水平轨迹改三次 Hermite，使抬脚/落地处与支撑期速度连续；保留双腿可达、末端误差与首尾循环检查。
- `tools/village/study_tailoring.py`：袖子按上臂/前臂投影重新分权重，肩部渐变混入躯干。肘部自然度仍不足。
- `tools/village/study_farmhouse.py`：两扇门的顶点改为铰链局部坐标，保持原场景位置。没有新增建筑类型。
- 三个对应 source 样板目录重新生成 blend/FBX/渲染/validation。
- 新增 `Assets/NewEra/Editor/ArtStudyCheck.cs`，菜单 `NewEra/Art Study/Import And Inspect`：复制样板、导入 Generic 动作、生成 URP 材质、采样蒙皮、尺度检查、门轴检查、RenderTexture 非空检测、保存场景与检查 Prefab。
- 新增 `Assets/NewEra/ArtStudy/**`：两份 FBX、十二张建筑表面贴图、材质、`MotionPreview.controller`（Speed 1/2 走跑 Blend Tree）、`MotionInspection.prefab`、`FarmhouseInspection.prefab`、`ArtInspection.unity` 及 Unity meta。这些是检查资产，不是批准正式模板。
- 仅同步本报告/索引/根交接，不改已有村庄、玩家脚本、构建设置或 DSH 资料。

## 实际测试

Blender 4.5.3 后台依次生成衣装与动作，住宅可独立生成；三个脚本最终退出 0。

- 人物权重和、内衣单连通/非流形检查通过。
- 动作最大链末端误差约 1.85e-7 m，首尾矩阵误差约 2e-18；虚拟支撑轨迹检查通过。仍只针对离散帧和指定速度，不证明真实脚掌接触。
- 住宅 FBX 回读 13 Mesh / 82580 三角面，坐标有限、全三角面检查通过。
- Unity 6.3.29f1 实际执行：

```powershell
& 'F:\Unity\6000.3.29f1\Editor\Unity.exe' -batchmode -projectPath 'F:\文艺复兴游戏开发' -executeMethod ArtStudyCheck.Run -quit -logFile 'F:\文艺复兴游戏开发\Logs\art012-unity-final.log'
```

- 最终进程退出 0，日志 `ART_STUDY_PASS skinMeshes=33 clips=2 shirtVertexMotion=0.0871 doors=2`。
- 衣服 BakeMesh 顶点采样最大位移约 8.7 cm，证明导入动画实际驱动蒙皮，不是只有动作文件存在。
- 两门实际旋转并检查包围盒中心位移，人物/房屋尺度范围检查通过，五张引擎截图非空。
- 首次开门图显示局部 Y 轴把门翻成平板，已改为绕世界竖直轴和铰链点旋转，重跑并查看图确认门保持竖直。
- 纠正 FBX 方向对应的相机位置及主光方向，降低灰泥法线强度。实际查看人物跑步和开门图；最终运行日志见上。
- 图片 `Logs/ArtStudy/walk.png`、`run.png`、`farmhouse.png`、`farmhouse-open.png`、`entrance.png`；检查结果 `result.txt`。日志目录可能被 Git 忽略，不声称已提交这些图片。

## 质量与未验证

- 人物衣袖肘部仍像分节，胸背硬壳，材质/脸/帽子/鞋裤仍不足；本轮权重调整并未彻底解决自然度。
- 尚未制作脚掌滚动、足底碰撞/坡地 IK、坐下/拾取等动作。Blend Tree 已生成，但未做 Play Mode 连续过渡测试；不能把采样截图称为完整运行动画验收。
- Unity 材质接入颜色/法线，粗糙度 PNG 尚未转换为 URP Smoothness；窑色变化也未完整保留。建筑仍有过规整/干净、木纹和细节问题。
- 门开关只是检查代码旋转，没有接入玩家交互/碰撞；住宅没有本轮导航/楼梯/室内通行测试。
- 没有执行新玩家构建、游戏玩法回归、帧率/LOD/遮挡验收，也没有专业或 AAA 质量批准。
- 当前检查场景已保存，可直接用 Editor 打开；没有启动网页或服务。

无新增购买、外部素材下载、Git 提交或推送。Unity 进程已退出，范围释放。后续应继续修动态衣装和完整脚掌接触，再做 Play Mode 过渡与通行测试。
