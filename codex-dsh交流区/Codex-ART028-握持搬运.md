# ART-028 人物握持与搬运

负责人 Codex，2026-12-07。本轮范围释放，未提交或推送。

## 实际改动

- 沿用独立农民源，未覆盖主村庄。检查64骨骼手掌/手指轴与衬衣修改器。
- 相比 ART027 四片段，新增 CarryIdle、CarryWalk、ReleaseObject，共七片段。伸手结束保留携带姿态，放下反向返回待机；手指加入近似卷曲，非逐物体接触解算。
- Unity 新增持物待机/行走 Blend Tree，携带限速1m/s，不能用2m/s速度播放1m/s片段；空手走跑不变。
- 道具偏移从腕骨原点移至掌内，补偿 FBX 骨骼缩放。接触点由导入模型姿态生成，不再硬编码错误坐标。
- 放下解除父子关系并保留当时位置，不再传送回出生位置。拾取严格限于这个定高接触站，不宣称支持任意位置拾取。

## 修改文件

- `tools/village/inspect_action_rig.py`
- `tools/village/study_character_actions.py`
- `tools/village/source/CharacterActions/FarmerActions.blend`、`.fbx`、`validation.json`
- `Assets/NewEra/Editor/CharacterActionsBuild.cs`
- `Assets/NewEra/CharacterActions/Runtime/CharacterActionDriver.cs`
- `Assets/NewEra/CharacterActions/Models/FarmerActions.fbx`及导入设置
- `Assets/NewEra/CharacterActions/Actions.controller`
- `Assets/NewEra/CharacterActions/Prefabs/FarmerActions.prefab`
- `Assets/NewEra/CharacterActions/Scenes/CharacterActionsReview.unity`
- `Assets/NewEra/CharacterActions/README.md`、任务索引、根交接。

## 实测

1. Blender4.5.3 `-b --python-exit-code 1 --python tools/village/inspect_action_rig.py`：成功。
2. Blender同参数运行 `study_character_actions.py`：成功；FBX空场景回读64骨骼/33蒙皮/7动作，UV检查通过。臂链误差约3.22e-7m，仅说明数学求解，不证明动作自然。
3. Unity6.3 `-batchmode -quit -executeMethod CharacterActionsBuild.Run`：最终退出0，`CHARACTER_IMPORT_PASS clips=7 shirtMotion=0.2986805`。
4. Unity `-batchmode -executeMethod CharacterActionsBuild.Play -characterAcceptance`：最终退出0，`CHARACTER_PLAY_PASS travelled=2.679998 pickup=1 carry=1 putdown=1`。检查携带状态、掌内局部偏移、道具尺寸、释放后位置不漂移；不是人工完整操作验收。
5. 已查看 `Logs/CharacterActions/carry.png`、`play-pickup.png`、`grip.png`。早期距离检查拒绝交互，后修正导入坐标；截图发现偏移受骨骼缩放放大，后修正并重跑。最终日志 `Logs/art028-import-final.log`、`Logs/art028-play-final.log`。

## 未达标与后续

- 握持只是近似卷曲：拇指未形成可靠对握，方块接触仍不自然。道具仍是测试方块，不是最终美术。
- 袖子鼓胀/肘部硬折未修好；本轮只做诊断，不宣称服装返工完成。
- 合成步态不是动捕，无脚掌滚动/地形IK、无任意目标伸手；释放物无刚体下落，暂会停在空中。
- 旧村庄玩家及其异常动作没有被本轮替换；建筑本轮无新增。仍需村庄建筑整合、酒馆门与内饰和职业互动。
- 7片段及Play通过不等于人物外观/动画自然度验收，更不代表整个村庄完成。
- 无新增外部素材导入、购买或Git提交。Unity/Blender运行后退出。
