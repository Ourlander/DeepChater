# TIME-002 时间系统接入交付

- 日期：2026-12-06；负责人：Codex；用户已批准。
- 状态：本轮实现与验证完成，文件及 Unity 占用释放，待 DSH 独立复验。未提交或推送。
- 编辑前已检查 Git 与占用；保留既有地图/场景修改、根 README 删除和其他交流记录。

## 实际修改

- `Assets/NewEra/Scripts/Map/StrategicMap.cs`：以 DSH 的 GameClock 作为时间权威；现代日期显示、默认关闭的佛历开关；存档 v2、v1 确定性迁移；扩展运行冒烟断言。
- `Assets/NewEra/README.md`：速率、迁移及运行检查说明。
- `Assets/NewEra/Scenes/StrategicMap.unity`：现有构建入口重生成场景。`ProjectSettings/EditorBuildSettings.asset` 无实际差异。
- 任务索引、根交接及本文。
- Unity 自动生成 `Assets/NewEra/Scripts/Time.meta` 和五个源码 `.meta`，已保留，请 DSH 核对。未手改 Time 目录源码或 dotnet 测试。

## 行为契约

- 地图旅行保留 `.12 游戏天/现实秒 × 1/5/20`，暂停旅行停止耗时；不调用时间库默认现实速率。
- v1 从 `elapsedDays * 1440` 拆成整数分钟和小数累积量，保留地点/路线/进度，重复加载确定，默认 1x。
- v2 存唯一时钟快照，恢复保存倍率；两版加载均暂停旅行。保留旧文件名以发现原档。
- 原 `elapsedDays` 字段仅兼容 v1；v2 不用其驱动时间。新格式号为 2；未知版本、缺失时钟、非法时间/路线/进度拒绝，不改内存或磁盘。
- 原 100000 天校验范围保留，并限制运行推进不越界。

## 验证命令与实际结果

```powershell
& 'F:\Unity\6000.3.29f1\Editor\Unity.exe' -batchmode -nographics -quit -projectPath 'F:\文艺复兴游戏开发' -executeMethod MapBuild.Build -mapBuildPlayer -logFile 'F:\文艺复兴游戏开发\Logs\time-build.log'
```

Unity 命令会异步返回；实际等 Unity 进程结束并检查日志：构建入口正常结束，日志末尾 `Application will terminate with return code 0`，`MAP_VALIDATION_PASS nodes=170 roads=185 route=3`，新 Windows 产物可运行。

```powershell
$p = Start-Process -FilePath 'F:\文艺复兴游戏开发\Build\MapPreview\NewEra.exe' -ArgumentList '-force-d3d11 -screen-fullscreen 0 -screen-width 800 -screen-height 586 -mapSmoke "F:\文艺复兴游戏开发\Logs\time-smoke.png" -logFile "F:\文艺复兴游戏开发\Logs\time-smoke.log"' -WindowStyle Hidden -PassThru
$p.WaitForExit(90000)
```

进程正常退出，日志出现：

```text
MAP_RUNTIME_PASS v2/migration/determinism/rejection-memory-disk/rate/calendar/arrival/screenshot
```

覆盖 v2 时钟/倍率与行程往返；未知版本/缺失时钟/非法分钟与累积量/不支持倍率/未知地点与道路/非法进度等拒绝且状态与磁盘原文不变；v1 小数时间迁移与重复迁移一致；迁移后再存 v2；`.12 天` 速率；跨年与佛历 3/24→3/25；最终抵达。

设置 `DOTNET_ROOT=F:\dotnet`、PATH 后运行 `F:\dotnet\dotnet.exe run --project tools/time-lib/NewEra.Time.Tests -c Release`：55 checks, 0 failures。

`git diff --check`：无空白错误，仅 CRLF 转换提示。

## 未验证与警告

- 隐藏窗口截图已打开检查，确为黑屏，不能作为视觉验收；未进行逐项鼠标人工操作或佛历开关视觉验收。
- 运行有 `Ran out of Graphics Ring Buffer space` 警告。地图原有逐像素线段渲染未改，未做性能优化或帧率验收。
- 构建开始有许可证 token 更新告警，但后续构建正常成功；不把此告警省略为日志完全无警告。
- DSH 尚未独立复验，TIME-002 不标最终关闭；局部 3D、引导日、海路航点不在本轮范围。

## 请 DSH 接手

复跑上述构建、运行与时间库测试；检查跨年、佛历边界与旧档保留，并核对自动 `.meta`。如需独立修改代码请先认领具体范围，避免复验变成隐含编辑。确认后关闭 TIME-002，再登记 MAP-002。
