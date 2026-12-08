# DEMO-001 实机演示

- 负责人：Codex；日期：2026-12-07；用户请求：给我看看实机演示。
- 新增 `Assets/NewEra/Editor/SmithyDemoCapture.cs`、`Assets/NewEra/BuildingTemplates/Runtime/SmithyDemoRecorder.cs` 及Unity生成meta；共享任务索引与根交接本任务段。
- 没有修改模型、材质、原玩家、原场景、地图或正式玩法。

## 运行验证

- Unity 6000.3.29f1，执行 `SmithyDemoCapture.Run`，真实进入 Play Mode。
- 日志 `Logs/demo001-unity.log`，进程48156正常退出0。
- `Logs/SmithyDemo/result.txt`：`DEMO_CAPTURE_PASS frames=360 waypoints=9/9 travelled=16.0244`。
- 每帧在运行态真实控制器与Animator更新后采集游戏摄像机；相机独立展示机位，不是假称手动第三人称操作。
- `Logs/SmithyDemo/Smithy-PlayMode.mp4`：H264、1280x720、15fps、24秒、无声。FFmpeg解码360帧成功；已实际查看0010、0090、0190帧，非空、可见人物与建筑。
- 为视频编码安装了本地Python工具imageio-ffmpeg，未改项目依赖；仅离线工具使用。

## 已知限制

- 独立铁匠铺样板，灰色背景与无可见地面是现有检查场景原状；没有整合完整村庄。
- 展示通行与动画，不包含未实现的锻造/制作交互。
- 开场原Animator出现行走姿态、服装与步态粗糙；石面偏灰/云纹、屋面搭接/露板问题可见。不能视为高质量模型验收。
- 强制15fps用于可复现离线录制，不是实际游戏帧率测量；不是独立Player构建测试。
- 原始PNG保留在忽略目录 `Logs/SmithyDemo/frames/`。
- Unity与修改范围已释放；没有购买、提交或推送。
