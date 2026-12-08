# ART-016 住宅通行与屋面 LOD

负责人 Codex，2026-12-07。本轮只升级独立住宅资产，不宣称村庄完成。

## 前后对比

之前：住宅只有近景屋面，无碰撞和真实玩家通行验收；底层空置，木纹为明显函数条纹。

现在：新增底层储粮箱、带斜撑置物架、空心陶罐、农具及侧棚承板；采用经官方 MD5 核对的 CC0 扫描木材，木构件按连通构件定纹理长轴并错开采样。加入两级结构化远景屋面，不对墙体/门窗盲目减面。独立检查场景复用现有玩家、门交互和第三人称相机，可在 Editor 中运行探索。

修复实际测试发现的问题：

- 上层门向外开启横挡外梯平台，改为向室内开启。
- FBX 模型实例禁止直接改门扇父级，组装时解包后设置独立中性门轴，保留 FBX 轴修正。
- 检查场景没有 VillageSession，补运行时玩家初始化。
- 保存 Prefab 时恢复关门状态，统一开门总览截图机位。
- 最远屋面初版过于棱角化，曲面分段由 2 改为 4 并重新检查截图。

## 修改文件

- 修改 `tools/village/study_farmhouse.py`。
- 新增 `tools/village/farmhouse_lod.py`、`farmhouse_wood.py`。
- 新增 `tools/village/reference/ART016/`：下载脚本、三张 JPG、来源和 MD5 元数据。
- 重生成 `tools/village/source/FarmhouseStudy/`：blend、主 FBX、两级屋面 FBX、材质图、五张 Blender 渲染图、两个验证 JSON。
- 修改 `Assets/NewEra/Editor/ArtStudyCheck.cs`。
- 新增 `Assets/NewEra/Editor/FarmhouseAccessCheck.cs`、`FarmhousePlayCheck.cs` 及 meta。
- 新增 `Assets/NewEra/ArtStudy/Runtime/FarmhouseWalkthrough.cs` 及 meta。
- 更新 `Assets/NewEra/ArtStudy/` 检查场景、Prefab、屋面资产、复用材质/贴图及导入 meta。
- 本报告、任务索引、根交接。

## 资产和功能清单

- 建筑：一栋两层农舍样件，17 个主 Mesh；不是新增多个住宅类型。
- 本轮新结构：底层储藏家具/器皿/农具、侧棚木承板、两级独立屋面 Mesh。
- 人物和动画：没有新增；复用已有农民和走跑动作，未解决人物质量问题。
- 交互：复用现有 `InteractableObject` 门行为；上下门分别配置世界竖直门轴和开门方向，未另写公共交互系统。
- 碰撞：静态 MeshCollider 保留实际门洞、楼梯和楼板；动态门扇用局部 BoxCollider。未做简化整屋碰撞代理，当前不能大量复制。
- 材质启用 GPU Instancing，但不把这个开关当作批次/帧率收益的实测。

## 实际测试

1. `powershell -NoProfile -ExecutionPolicy Bypass -File tools/village/reference/ART016/fetch_wood.ps1`：三文件 MD5 全部匹配官方 API。
2. Blender `-b --python-exit-code 1 --python tools/village/study_farmhouse.py`：最终退出 0，日志 `Logs/art016-blender-accepted.log`。
3. 主 FBX 空场景回读：17 Mesh，94370 三角面，有限坐标/全三角面通过；LOD FBX 也实际回读并检查 UV/面数。
4. Unity `-executeMethod ArtStudyCheck.Run -quit`：最终退出 0，`Logs/art016-unity-accepted.log`，无脚本编译异常或 Prefab 重挂父级错误。
5. 编辑器物理：上下门关闭阻挡、打开胶囊通行；CharacterController 穿门、上梯、平台转向入室，目标误差约 0.005 m。
6. 屋面面数：LOD0 57420，LOD1 12112，LOD2 3712。只减少屋面；主建筑其他结构不随 LOD 消失。总可见模型对应约 94370 / 49062 / 40662 三角面，不是整屋减少 94%。
7. Unity `-executeMethod FarmhousePlayCheck.Run -farmhouseAcceptance`（不带 `-quit`，测试结束自行退出）：最终退出 0，日志 `Logs/art016-play-accepted.log`，`Logs/ArtStudy/play-result.txt` 为 PASS。
8. Play Mode 使用真正 `VillagePlayer.Step` 和 `InteractableObject.Interact`：关闭底层门阻挡、开门进入、上完整外梯、关闭上层门阻挡、开门进入上层、出门下梯均通过。不是只改 Transform 的假通行测试。
9. 已实际查看 Unity 底层/上层室内、眼高门口、LOD1/2 总览，返工木材亮度与最远屋面分段。截图在 `Logs/ArtStudy/`。没有取得 Play Mode 截图，不把编辑器渲染冒称运行截图。

## 操作入口

Unity 打开 `Assets/NewEra/ArtStudy/ArtInspection.unity`，正常 Play 可使用现有移动/相机和 E 门交互。验收驱动只有传入 `-farmhouseAcceptance` 时才自动控制，正常 Play 不接管玩家。

可通过菜单 `NewEra/Art Study/Import And Inspect` 重建样件检查场景；这会覆盖该独立检查场景，不能在其中保存正式关卡编辑。

## 来源与质量限制

Poly Haven 的 Rough Wood，作者 Rob Tuytel，官方 API `info/rough_wood` / `files/rough_wood`；实际读取官方 license 页面确认 CC0 和商业使用许可。原图下载位置、哈希、字节数见 `tools/village/reference/ART016/provenance.json`。该现代木材表面不是 1500 年托斯卡纳历史证据。未购买或取得新的 Asset Store/Mixamo 模型。

仍未完成：教堂/酒馆/铁匠铺和全村升级；高质量人物/衣装；专业动作；室内合理光照烘焙；整体玩法回归与独立 Player 构建；Occlusion 实测、性能采样与简化碰撞；屋面 LOD 自动距离切换的多视角检查。当前强制 LOD 截图验证不能替代全部切换测试。

模型仍有均匀接缝、抹面损坏波形感、木材老化过于一致、陶罐硬折线、少量楼板缝隙漏光和材质层次不足。室内家具可见，但空间陈设与历史细节需要继续改。**不批准为高质量正式模板，不批量扩房型，不替换现有村庄。**

## Git 与释放

未提交、未推送；按共享约定保留全部其他参与者修改及 README 删除。无新增 Git 提交记录。最终 Unity/Blender 实例退出后释放本轮占用和编辑范围。
