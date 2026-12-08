# ART-026 双层乡村酒馆结构样板

Codex；2026-12-07。用户确认先村庄后城市，增加参考学习。本轮完成一个双层酒馆结构验证，不声称完成村庄。

## 新增文件

- `tools/village/build_tavern_template.py`
- `tools/village/source/TavernTemplate/TuscanTavern.blend`、主FBX、manifest和Shared木材纹理
- `Assets/NewEra/BuildingTemplates/Tavern/Models/TuscanTavern.fbx`
- 同目录 `Prefabs/Tavern.prefab`、`Definitions/Tavern.asset`、`Scenes/TavernReview.unity`、`Runtime/TavernWalkthrough.cs`及meta
- `Assets/NewEra/Editor/TavernTemplateBuild.cs`及meta
- `docs/美术资产/村庄建筑参考与缺项.md`、本报告、索引与根交接对应段

既有模板、公共控制器、DSH地图和原始资料未修改。未购买、提交或推送。

## 模型与学习应用

新增ARC-TS-022结构样板：约7×5.3米主楼，厚墙、两层独立地板/楼梁、真实门窗、19级外石梯、上层平台/护栏、屋架/承板/独立曲面瓦、烟道和木招牌。共17网格。底层入口在后侧，上层外梯入口在前侧；不是既有农舍换色。

对照本地DSH聚落建筑资料、根建模资产表，应用乡村外楼梯、缓坡陶瓦和厚墙小窗等要求。采用连续灰泥墙，避开上一批石墙明显的三角面明暗问题；但墙面仍平、重复、细节不足。历史尺寸是推测，没有实测复原依据。

线上参考检索没有返回可核验正文，未成功下载新参考图或第三方模型，不能称完成一轮优秀作品研究。已记录候选方向与许可检查要求，城市宅邸仅可参考构造，不能直接套成乡村建筑。

## 实际验证

- Blender4.5.3：`-b --python-exit-code 1 --python tools/village/build_tavern_template.py`；主FBX空场景回读，17网格、UV与坐标检查通过。日志`Logs/art026-blender.log`及空错误日志。
- Unity6000.3.29f1：`-batchmode -quit -executeMethod TavernTemplateBuild.Run`；最终`Logs/art026-unity-final.log`退出0，`TAVERN_TEMPLATE_PASS`。底层、二层、上层平台均检查脚下地板与站立胶囊。
- 首次平台检测失败，确认FBX导入横向坐标与原脚本预期相反；修正站位与路线后重跑通过，没有修改模型以掩盖失败。另移除挡住后门的石裙段，并将招牌移到地面入口侧。
- 实际Play：`-batchmode -executeMethod TavernTemplateBuild.Play -tavernAcceptance`；`Logs/art026-play.log`七个路线点通过，二层高度检查通过；`Logs/TavernReview/play-result.txt`为`TAVERN_PLAY_PASS travelled=19.09604`。真实CharacterController从地面登梯、进上层再下梯；没有逐点传送。
- 已查看`Logs/TavernReview/front.png`与`rear.png`，另生成`upper.png`。没有录制视频、没有人工逐键试玩。

## 限制

没有门扇/开门交互、家具、壁炉内部、厨房、交易/住宿/NPC；没有LOD和原村庄落位。没有测试底层入口实际玩家进出、所有窗洞或完整村庄回归，没有Player打包与性能测试。护栏仍需安全和时代形式审查，外楼梯砌体立面需要真实石材与排水细节，灰泥缺磨损与补修层次，配色/照明仍是检查场景。

该样板尚未纳入既有十五项资产登记，不以新增结构宣称高质量成品或完成P0。`artApproved=false`。下一轮先补酒馆门与本体细节，再按村庄缺项推进，暂不制作城市建筑。Unity/Blender已退出，编辑范围释放。
