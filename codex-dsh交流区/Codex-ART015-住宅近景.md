# ART-015 住宅近景返修

2026-12-07，Codex。本轮只打磨现有住宅，不新增房型，不改人物、DSH 地图或可玩村庄。

## 实际改动

- 新增 `tools/village/farmhouse_joinery.py`：按材料/二面角选择石构件与木件边缘，边权控制倒角；不对整面开孔墙倒角。石材 4 mm，木门/棚架 1.8 mm。
- `study_farmhouse.py`：接入指定边缘处理；木材程序纹理增加节疤绕纹/细裂，陶瓦底色降低饱和鲜亮感。程序材质不是扫描或高模烘焙。
- `farmhouse_surfaces.py`：旧椭圆抹面残片改为墙脚上侵的连续起伏边缘，各朝向不同相位。第一轮仍有墙面分块细缝，焊接/共面消融后重新生成。
- `ArtStudyCheck.cs`：新增视点高度 1.65 m 的透视门口截图 `Logs/ArtStudy/door-eyeheight.png`，不再只依赖俯视正交图。
- 重新生成 source/FarmhouseStudy 及 Assets/NewEra/ArtStudy 的住宅 FBX、材质、贴图、Prefab、场景；ART014 对照图保留 `Logs/ArtStudy/art014-*.png`。

## 学习与依据

实际 HTTP 200 读取 Blender 4.5 官方 Bevel 文档的 Clamp Overlap / Harden Normals 段落：
https://docs.blender.org/manual/en/4.5/modeling/modifiers/generate/bevel.html

本轮采用指定边权和 Clamp Overlap。未启用 Harden Normals，不宣称已经实现其效果。web 搜索/打开接口空返回，实际正文经 Invoke-WebRequest 获取。没有新历史证据；仍沿用 ART014 核验过的 DSH/官方旅游参考与 CC0 石墙来源，不把磨损轮廓当考古还原。

## 实测

- Blender `-b --python-exit-code 1 --python tools/village/study_farmhouse.py` 最终退出 0；日志 `Logs/art015-blender-final.log`。
- 15 Mesh、23454 源顶点、92798 导出三角面；FBX 空场景回读、全三角面和有限坐标通过。
- 新边缘倒角首轮 119826 三角面；检查后分段从 2 降到 1，最终 92798，仍高于 ART014 的 79802，尚未达到性能目标。
- Unity 6000.3.29f1 batchmode `ArtStudyCheck.Run` 最终退出 0；日志 `Logs/art015-unity-final.log`，未匹配到 C# 编译错误或 Exception。
- 既有 33 蒙皮网格/两动作/两门/五瓦色/五类材质贴图检查通过。不是新增人物或动画成果。
- 实际查看 Unity 住宅全景、砌体近景、眼高门口图；修缝后重看眼高图。门框边缘可辨，椭圆贴片轮廓消失，主体仍过平。

## 未完成与限制

- 没有 Play Mode、碰撞通行、正式游戏构建或完整玩法回归。
- 门板仍显条纹化，灰泥大面积欠细节，露石边缘过于波形化；石材/木材/金属质感仍未达标。
- 门铰链/门闩仍需完整结构检查，不能把可转动当成装配真实。
- 无 LOD，高模仍偏重；不能列正式模板，更不是整村建模完成。
- 无 Git 提交/推送、无购买。Unity 已退出，编辑范围释放。
