# ART-027 人物建模与动作衔接研究

Codex，2026-12-07。用户恢复人物与动作交互开发；先村庄后城市的顺序不变。本轮独立样板，不替换主村庄玩家，不新增城市建筑。无购买、提交或推送。

## 本轮学习与检查

web检索没有返回正文，随后实际用PowerShell Invoke-WebRequest读取以下官方页，HTTP200：

```text
https://docs.blender.org/manual/en/latest/modeling/modifiers/deform/armature.html
https://docs.unity3d.com/6000.3/Documentation/Manual/BlendTree-1DBlending.html
https://quaternius.com/packs/universalanimationlibrary.html
```

Blender页说明Preserve Volume与普通骨骼变形的区别：本轮在独立源样板中统一普通线性蒙皮，避免把Blender体积保持预览误当作Unity默认蒙皮效果。Unity页用于1D BlendTree参数/阈值学习；Quaternius官方页确有CC0文字，但**没有下载动作文件，本轮动作不是它的动画**。没有完成Mixamo导入。

现有运动研究动作按1m/s走、2m/s跑，公共VillagePlayer用3.1/5.7m/s；这是已确认的速度不匹配，不宣称是全部异常动作的唯一原因。原公共控制器未改，本轮独立控制器采用1/2m/s。

## 实际修改

- `tools/village/study_character_actions.py`：读取既有MotionStudy，不修改旧源。外衣2350顶点增加毫米级几何起伏；为缺失UV的小部件补平面UV，非专业重拓扑或完整UV展布。
- 新增原创QuietIdle与ReachObject，保留既有ContactWalk/ContactRun，共4骨架动作；Reach双骨骼求解、首尾连续检查。不是动捕。
- `tools/village/source/CharacterActions/`：可编辑blend、FBX与validation。
- `Assets/NewEra/CharacterActions/`：独立模型、0/1/2m/s BlendTree、非循环Reach状态、样板Prefab/场景、运行控制器与README。
- `Assets/NewEra/Editor/CharacterActionsBuild.cs`：导入与BakeMesh采样、截图、Play状态和接触检查。
- 本报告、任务索引与根交接本任务段。

## 验证与修复

1. Blender首轮目标超出臂长，保留断言，调整目标与直臂起点。第二轮回读发现旧小部件无UV，补UV后重新导出。
2. 最终`Logs/art027-blender-final.log`：`CHARACTER_ACTIONS_MODEL_PASS`，64骨骼、33蒙皮网格、4骨架动作、2350外衣形变顶点，最大链误差约3.36e-7m，错误日志为空。误差仅说明离散IK求解，不证明自然或无穿插。
3. Unity`CharacterActionsBuild.Run`，`Logs/art027-unity-final.log`退出0，`CHARACTER_IMPORT_PASS clips=4 shirtMotion=0.3102086`。BakeMesh证明伸手驱动衣服，不是静止模型。
4. 首轮Play走1秒、跑0.5秒、拾取一次、放下一次，累计2.059999m通过。接触日志时断言Animator当前为Reach。
5. 已看首轮运行截图，发现道具挂到缩放骨骼后过小；修复保持世界尺寸并加入断言。人物与道具合并为同一Prefab根以保存内部引用，修复后重跑最终测试。
6. 最终Play证据为`Logs/art027-play-final.log`与`Logs/CharacterActions/play-result.txt`，结果`CHARACTER_PLAY_PASS travelled=2.059999 pickup=1 putdown=1`，接触动画状态及尺寸断言通过。已看最终`play-pickup.png`，道具可见，但手掌接触/抓握仍不自然。另有`play-putdown.png`、导入截图`idle.png`、`reach.png`。使用真实CharacterController和Animator，不是逐帧改人物Transform；测试为了可达性把道具先摆到手附近，不是主村庄自由拾取验收。Unity/Blender最终已退出。

命令：Blender `-b --python-exit-code 1 --python tools/village/study_character_actions.py`；Unity先`-batchmode -quit -executeMethod CharacterActionsBuild.Run`，再`-batchmode -executeMethod CharacterActionsBuild.Play -characterAcceptance`。

## 明确限制

- 人物仍为既有农民基础模型，未完成新职业/女性角色、面部、鞋帽或服装专业重建。外衣仍偏硬，袖窿/肘部鼓胀，自然度未验收。
- 只增加待机与伸手研究；拾放复用同一Reach片段。没有手指抓握、持物行走姿态、坐下/工作/转身专用动作、地面拾取或脚掌滚动/坡地IK。
- 物品在0.64秒挂到手上；不是动作事件或目标自适应IK。放下回原测试位置，不是任意地面放置。自动测试放近道具，**不能声称手已精确够到任意目标**。
- 只是匹配研究动作的配置速度，没有测实际连续脚底滑移、所有插值帧或长时间混合过渡。旧村庄控制器和旧人物动画未修复。
- 没有本轮建筑新模型、主村庄接入、存档/背包集成、Player打包/性能或人工逐键验收。建筑任务仍接ART026酒馆，不能因本轮人物研究宣称村庄完成。
