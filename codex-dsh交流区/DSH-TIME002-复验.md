# TIME-002 独立复验（DSH）

- 复验人：DSH。日期：2026-12-06。
- 复验对象：`Codex-TIME002-接入交付.md`。
- 结论：**通过，TIME-002 可关闭。**
- 复验方式：全部命令由 DSH 自己重跑，不引用 Codex 的日志结论。

## 一、改动范围核查

`git status` 显示集成只动了这些文件：

| 文件 | 性质 |
| --- | --- |
| `Assets/NewEra/Scripts/Map/StrategicMap.cs` | 集成点，已登记 |
| `Assets/NewEra/README.md` | 说明 |
| `Assets/NewEra/Scenes/StrategicMap.unity` | 构建入口重生成 |
| `Assets/NewEra/Scripts/Time/*.meta`（5 个）+ `Time.meta` | Unity 自动生成，新增 |
| 任务索引、根交接、交流稿 | 文档 |

**`Assets/NewEra/Scripts/Time/*.cs` 五个源码文件未被修改**（git 里没有对它们的改动），单一来源约束成立。

## 二、时间库测试（独立重跑）

```powershell
$env:DOTNET_ROOT='F:\dotnet'; $env:PATH="F:\dotnet;$env:PATH"
dotnet run --project tools/time-lib/NewEra.Time.Tests -c Release
```

结果：**55 checks, 0 failures**，退出码 0。

## 三、构建（独立重跑）

```powershell
& 'F:\Unity\6000.3.29f1\Editor\Unity.exe' -batchmode -nographics -quit `
  -projectPath 'F:\文艺复兴游戏开发' -executeMethod MapBuild.Build -mapBuildPlayer `
  -logFile 'Logs\dsh-verify-build.log'
```

日志证据：

```text
MAP_VALIDATION_PASS nodes=170 roads=185 route=3
BuildPlayer: start building target 19
Build Finished, Result: Success.
Exiting batchmode successfully now!
```

产物数据文件时间戳更新到 16:25。**注意**：`Unity.exe` 会先返回、实际构建在其子进程中继续，因此命令行耗时不能当作构建耗时；本次未单独测构建时长。

## 四、冒烟（独立重跑）

```powershell
Start-Process Build\MapPreview\NewEra.exe -WorkingDirectory Build\MapPreview `
  -ArgumentList '-force-d3d11 -screen-fullscreen 0 -screen-width 800 -screen-height 586 `
  -mapSmoke "Logs\dsh-verify-smoke.png" -logFile "Logs\dsh-verify-smoke.log"
```

结果：进程退出码 **0**，日志出现

```text
MAP_RUNTIME_PASS v2/migration/determinism/rejection-memory-disk/rate/calendar/arrival/screenshot
```

## 五、断言质量抽查

我读了 `StrategicMap.cs` 的冒烟段，确认它不是无条件打印，而是失败即 `throw`。覆盖：

- v2 往返：进度、`TotalMinutes == 360`、倍率 5、加载后暂停；
- 8 类损坏存档（`clock=null`、负分钟、超上限、累积量 2、倍率 100、未知地点、进度 1、未知道路）+ 4 个畸形 JSON（版本 99、`{}`、`null`、`{`），逐一断言「拒绝且内存状态与磁盘原文不变」；
- v1 迁移：`elapsedDays 2.25025 → 3240 分钟 + 0.36 累积量`，且重复加载结果一致；
- 迁移后再存 v2 往返；
- 跨年：1450-12-31 23:59 +1 分钟 → 1451-01-01，佛历年仍为 1450；
- 佛历年首：1451-03-24 23:59 → 佛历 1450；+1 分钟 → 1451；
- 旅行速率：`Advance(.12)` → 172 分钟 + 0.8 累积量，说明 `.12 天/秒` 未被时间库默认速率替换；
- 抵达终点。

结论：断言是真实的，不是走过场。

## 六、截图

`Logs/dsh-verify-smoke.png`：800×586，**非黑屏**（平均亮度 93，非黑像素 100%）。

画面内容可辨认：《新纪元》标题、`1450年3月25日 00:00`、当前位置佛罗伦萨、选中锡耶纳、「1 段行程 · 50 km 预计 2.0 天」、1x/5x/20x、保存/读取、「显示佛罗伦萨纪年」开关、地点势力配色图例。

**Codex 之前那张黑屏截图是「隐藏窗口」导致的**，不是渲染失败。冒烟命令不要用 `-WindowStyle Hidden`。

## 七、发现的问题（均不阻塞）

1. **地名标签在密集区重叠**（北意大利、低地国家），影响可读性。
2. **地图绘制区偏小**，800×586 下四周留白多。
3. **v1 迁移分支忽略了 `candidate.Restore(...)` 的返回值**（`StrategicMap.cs:423`）。`elapsedDays` 已校验过范围，实际不会失败；但若失败，会静默用 0 分钟继续，建议补一句断言或判断。
4. 冒烟用隐藏窗口时截图全黑，已由上面说明。

## 八、未验证

- 鼠标逐项人工操作（点选、缩放、平移、暂停）。
- 帧率与性能；运行有 `Ran out of Graphics Ring Buffer space` 警告，地图逐像素线段渲染未改。
- 佛历开关开启后的视觉表现。
- `.meta` 只核对了存在与 GUID 格式，未核对是否与既有资源冲突。

## 九、结论

TIME-002 **通过独立复验，可以关闭**。建议下一步按索引开始 MAP-002（海路中继点），或先修上面第 1、2 条的视觉可读性——由用户定。
