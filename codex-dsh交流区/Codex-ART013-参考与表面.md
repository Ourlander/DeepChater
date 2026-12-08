# ART-013 参考学习与表面修正

2026-12-07，Codex。完成本轮独立样件修改，不代表村庄建模完成或原型通过美术验收。

## 实际阅读

网页搜索工具无内容返回，改用 PowerShell Invoke-WebRequest，以下两页实际 HTTP 200，提取并阅读相关正文：

1. Blender 官方 Weight Paint / Editing：
   https://docs.blender.org/manual/en/latest/sculpt_paint/weight_paint/editing.html
   阅读 Smooth、Normalize All、Transfer Weights、Limit Total。理解相邻顶点平均、平滑强度/次数，以及过度平滑会损害细节。本轮采用自写邻接扩散，非声称与官方算子逐项一致。
2. Unity 官方 URP Lit：
   https://docs.unity3d.com/Packages/com.unity.render-pipelines.universal@17.0/manual/lit-shader.html
   阅读 Metallic Alpha、Smoothness、Normal Map。结合本机 PackageCache 的 LitInput.hlsl/Lit.shader 核对实际通道、关键字和属性；没有只凭网页字段猜测。
3. 重新阅读 DSH `docs/资料库/08-托斯卡纳垂直切片美术参考.md` 建筑与陶瓦部分。保留其现代参考/推测标签，不把现代尺寸当成 1500 年原状证据。

前两项是技术资料，不是优秀美术作品研究，也不是历史服装证据。本轮未取得新动捕/商店资产，未完成用户期望的高水平作品拆解。

## 改动与前后对照

- 人物：缝合衬衣的 2173 个局部顶点进行 16 次邻接权重平滑，保留每顶点最多四骨骼并归一化。没有新增服装数量。实际 Unity 对照改善不明显，肘部硬折仍在，不能宣称人物质量显著提升。
- 建筑：表面噪声由相乘正弦条纹改为周期随机格点插值；石材/木材/陶瓦/灰泥采用不同粗糙度基值。Unity 对照中明显斜向波纹消失，但灰泥仍平、石材细节仍弱。
- 导入：四张粗糙度图实际转换为 RGB=0、Alpha=1-roughness 的非金属光滑度图，线性导入并接 URP MetallicGlossMap。恢复五个瓦片烧制色阶；不是新模型或高模烘焙。
- ART012 对照图保留于 `Logs/ArtStudy/art012-*.png`；本轮相同镜头为 `walk.png`、`run.png`、`farmhouse.png`、`farmhouse-open.png`、`entrance.png`。Logs 不作为正式资源提交。

## 修改文件

- `tools/village/study_tailoring.py`
- `tools/village/study_farmhouse.py`
- `tools/village/source/TailoringStudy/**`、`FarmhouseStudy/**`、重新生成 `MotionStudy/**`
- `Assets/NewEra/Editor/ArtStudyCheck.cs`
- `Assets/NewEra/ArtStudy/**`：重新导入 FBX、材质、图、Prefab、检查场景，新增四张 `*_MetallicSmoothness.png` 及 meta
- 本报告、任务索引和根交接

没有修改 `study_motion.py` 的动作算法、现有可玩村庄或冻结 Godot 工程。未新增建筑、人物类型或动画片段。

## 实际验证

- 安装路径内 Blender 4.5.3，`-b --python tools/village/study_tailoring.py`：退出 0；单连通、非流形内部边 0、无无效权重。
- 同方式执行 `study_farmhouse.py`：退出 0；FBX 回读 13 Mesh、82580 三角面、有限坐标通过。
- 同方式执行 `study_motion.py`：退出 0；64 骨骼、两动作回读和既有踝目标/循环检查通过，不等于自然步态。
- Unity 6000.3.29f1 batchmode，`-executeMethod ArtStudyCheck.Run -quit` 最终退出 0；见 `Logs/art013-unity-final.log`。
- 四类光滑度字节范围：石材 28–55、木材 54–88、陶瓦 36–70、灰泥 7–35。断言实际材质连接、关键字、倍率和五种瓦色通过。
- `ART_STUDY_PASS skinMeshes=33 clips=2 shirtVertexMotion=0.0871 doors=2 kilnTints=5 packedSurfaces=4`。
- 实际查看同镜头 Unity 走路与住宅图并与 ART012 对照。非空断言不是美术达标判断。
- 全仓 `git diff --check` 因既有 InputManager.asset 尾空格失败；不修改无关文件，不声称全仓检查通过。

## 尚未完成

- 衣袖硬折、上衣硬壳、衣片松量/自然布褶、脸部材质仍不达标；权重平滑不够，需要返修裁片和姿态，再做关节极限图。
- 当前建筑仍过于规则，没有完成参考作品级的造型、石灰抹面层次和真实材质生产。
- 没有 Play Mode 连续动作、碰撞通行、完整玩法回归或新可执行版本；仅独立引擎采样检查。
- 没有批准正式模板库，不批量复制样件；没有达到 RDR/AC 质量。
- 无购买、Git 提交或推送。Unity 已退出，编辑范围释放。
