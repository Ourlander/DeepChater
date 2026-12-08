# ART-010 接缝与屋面

2026-12-07，Codex。继续原样板，不扩地图、不覆盖现有游戏。

## 实际修改

- `tools/village/study_tailoring.py`：统一焊接重复顶点、重算法线，清理开领留下的孤立点；袖窿补肩弧边界，建立内衣连通性断言；输出独立蒙皮 FBX，不含动画。
- `tools/village/study_farmhouse.py`：新增屋瓦下独立承托板，修正木材 UV 使纹理沿各面的长边排列。该规则仍非逐构件手工 UV，不适用于所有端面。
- 更新 `source/TailoringStudy/` 和 `source/FarmhouseStudy/` 的模型、渲染及验证文件；人物新增 `TailoringStudy.fbx`。
- 本报告、任务索引、根交接。没有修改 DSH 正在更新的地图、原始材料、冻结工程或 Unity 资源。

## 检查结果

实际运行 Blender 4.5.3 `--background --factory-startup --python-exit-code 1 --python` 分别执行上述两脚本，最终退出 0。

- 人物：21 衣装/饰边 Mesh，10596 源顶点；权重和检查通过；内衣单一连通分量，非边界非流形边为零。216 条开放边包含领/下摆/袖口等，未逐条分类，不能宣称完全无缺口或无自交。
- 新增连通性检查首次失败，发现领口孤立顶点后清理；随后检查循环变量与材质同名导致执行失败，改名后完整重跑成功。没有删除断言绕过失败。
- 人物 FBX 在空场景实际回读，断言 1 骨架、64 骨骼、33 Mesh，33 Mesh 全部有 Armature 修改器，退出 0。未检查完整动画、UV 或逐顶点导出权重一致性。
- 农舍：13 对象、22297 源顶点；FBX 回读 13 Mesh、81548 三角面，全三角面和有限坐标断言通过。
- 实际查看人物背部放臂、最终小幅抬臂和农舍室内图。此前肩接片密集条纹消失，室内瓦下有承托板。人物仍有袖窿夹皱和硬壳轮廓，建筑仍缺可信磨损与生活细节。
- 未启动 Unity、未做新模型运行/碰撞/动画验收。本轮没有新增交互、职业或动作，不引用旧玩法测试冒充本轮验证。

## 未完成

真实布料张力、肩部自然变形、最终 UV/贴图、其他职业角色、建筑其余类型升级、LOD/性能及 Unity 接入均未完成。样板不列正式模板，不宣称全村完成或达到商业作品水平。

人物背面：`tools/village/source/TailoringStudy/arms-down-back.png`。
人物动作：`tools/village/source/TailoringStudy/arms-raised.png`。
农舍室内：`tools/village/source/FarmhouseStudy/upper-interior.png`。

未购买、提交或推送，无本轮 Git 提交。Unity 未占用，编辑范围释放。
