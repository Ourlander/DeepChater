# Unity 迁移方案

- 决策：2026-12-06 用户第三次、也是**最终**锁定 **Unity**。引擎决策历史与理由见 `docs/新纪元-基准对照.md` 8.1 / 8.5 / 8.6。
- 现状：`LivingVillage/`（Godot）冻结只读；UE5 **没有安装**（只下载了 215 MB 的启动器安装包，引擎一个字节都没下），所以这次改判没有沉没成本。
- 16 GB 内存对 Unity 够用，加内存不再是开工前提（加了对编辑器流畅度仍有帮助，但不阻塞）。

## 为什么是 Unity

| 你们的条件 | Unity 的对应 |
| --- | --- |
| 16 GB 内存 | 编辑器 + VS 可跑，不像 UE5 那样吃紧 |
| 三人零基础 | C# 比 C++ 平缓；AI 对 C# 的生成质量也更稳 |
| 需要大量中世纪资产 | Asset Store 生态最大，房屋/角色/动画/地形都能补 |
| 设计已缩减为"战略地图 + 局部 3D" | 不需要 UE5 的大世界流式加载能力 |
| PC 优先、未来可能主机 | 原生支持 |

放弃 UE5 的代价说清楚：**放弃了更高的画面上限和更现成的动画系统**，换来的是能更快跑起来、更少被工具链拖住。

## 环境准备

| 内容 | 建议路径 | 说明 |
| --- | --- | --- |
| Unity Hub | `F:\Unity\Hub` | 管理版本与工程 |
| Unity 6 LTS | `F:\Unity\6.x` | **选 LTS，不选 Tech Stream** |
| Visual Studio 2022 社区版 | `F:\VS2022` | 只需「.NET 桌面开发」+「使用 Unity 的游戏开发」工作负载，比 UE 的 C++ 负载小得多 |
| Unity 工程 | `F:\NewEra` | 保持纯英文路径 |

**路径仍然用英文。** Unity 对中文路径比 UE 宽容，但 Git、构建脚本和部分插件仍会出问题，没必要赌。

## 工程结构

```
F:\NewEra\
├── Assets\
│   ├── Scenes\          # StrategicMap.unity、Village.unity、Encounter_ForestRoad.unity
│   ├── Scripts\
│   │   ├── Core\        # WorldState、GameClock、EventBus
│   │   ├── Map\         # 战略地图、路线计算
│   │   ├── Travel\      # 旅行推进、速度档位、事件触发
│   │   ├── Scenario\    # 3D 场景加载与结果回写（唯一入口）
│   │   ├── Building\    # 定义/配方/实例
│   │   └── Save\        # 版本化存档、校验、迁移
│   ├── Data\            # ScriptableObject：地点、道路、事件、建筑、配方
│   ├── Art\
│   └── UI\
├── Packages\
└── ProjectSettings\
```

## 从已有两份方案继承什么

不是迁代码，是迁结论：

| 已有资产 | Unity 里的落点 |
| --- | --- |
| 世界状态分层（clock / world / map / travel / player / buildings / scenario） | `Core/WorldState` 单例 |
| 版本化存档：先完整校验再恢复、临时文件替换、未知版本拒绝 | `Save/` 模块，沿用同一套规则 |
| 数据外置 + 启动校验 | ScriptableObject + 启动时校验校验器 |
| 守恒不变量（金额、材料、经验对得上） | EditMode / PlayMode 测试用例 |
| 首切片 S0–S4 的拆分与验收 | `ROADMAP.md` |
| `docs/资料库/` | 直接可用，与引擎无关 |

**明确作废**：`*.gd`、`*.tscn`、Godot 资源结构；UE5 方案里的 UMG / Data Asset / World Partition 术语。

## 关键系统映射

| 需求 | Unity 做法 |
| --- | --- |
| 战略地图 | UGUI（或 UI Toolkit）+ 道路图 ScriptableObject；路线用 A\* 或 Dijkstra |
| 旅行推进 | `TravelService` + `GameClock`，按分钟 tick，跨检查点 roll 事件 |
| 3D 场景切换 | `SceneManager.LoadSceneAsync`，进出统一走 `ScenarioManager` |
| 场景结果回写 | 场景只读 `WorldState`，结束时由 `ScenarioManager` 写回，**场景不得自己存盘** |
| 建筑 | `BuildingDefinition` / `BuildingRecipe`（SO）+ 实例进存档 |
| 施工进度 | 数据，不是动画状态：`progress` 与 `stage` 存档，加载时按数据还原外观 |

## `.gitignore` 与 LFS

- `.gitignore` 已加入 Unity 生成物：`Library/`、`Temp/`、`obj/`、`Build/`、`Logs/`、`UserSettings/`、`*.csproj`、`*.sln`。
- LFS 已覆盖 `.fbx`、`.png`、`.jpg`、`.glb`、`.wav` 等二进制。
- **`.asset` / `.prefab` / `.unity` 是 YAML 文本，不要走 LFS**，否则无法 diff 和合并。

## 验证清单（一周内完成）

| # | 项目 | 记录 |
| --- | --- | --- |
| 1 | Unity Hub 装好并能登录 | 版本号 |
| 2 | 新建 3D (URP) 工程到 `F:\NewEra` | 工程路径 |
| 3 | 编辑器冷启动时间 | 秒表，三次取中位 |
| 4 | 第三人称控制器能走能跳 | 用免费 Starter Assets 或自写 |
| 5 | 1080p 稳定 60 FPS | Profiler / 帧计数 |
| 6 | 打一次 Windows 包 | 耗时 + 体积 |
| 7 | 提交并推送到 DeepChater | 提交哈希 |

### 实测结果（2026-12-06，DSH 执行）

| # | 项目 | 结果 |
| --- | --- | --- |
| 1 | Hub 与账号 | ✅ Hub 4.0.2 + CLI 1.3.0；已登录并激活 Unity Personal |
| 2 | 新建 3D (URP) 工程 | ✅ `F:\NewEra`，创建耗时 **170.4 s** |
| 3 | 编辑器启动 | 首次 **133.9 s**（含资源导入）；热启动 **15.4 s** |
| 4 | 第三人称控制器 | 模板自带，**未实际操作验证** |
| 5 | 1080p 60 FPS | **未测**——模板场景过于简单，帧率没有参考意义，需在有内容的场景复测 |
| 6 | 打包 StandaloneWindows64 | ✅ **108.4 s**，产物 **98.6 MB / 179 文件**，可正常启动 |
| 7 | 提交推送 | ⏳ 待定，见下方「待决」 |

环境事实：

- 编辑器 `F:\Unity\6000.3.29f1`，**7.82 GB / 50083 文件**。
- 许可证：Unity Personal（已登录账号，已接受编辑器软件条款）。
- 工程源文件（Assets + Packages + ProjectSettings）只有 **0.2 MB / 61 文件**；`Library` 1.93 GB 不入库。
- 打包产物窗口标题 `NewEra`，10 秒后仍在运行。

**结论**：核心项通过，工具链没有拖后腿。唯一实质风险仍是 16 GB 内存下的日常流畅度——热启动 15.4 s 是好的信号，但要等有内容的场景才能下结论。

**待决**：Unity 工程在 `F:\NewEra`，**不在仓库 `F:\文艺复兴游戏开发` 内**。仓库路径含中文，Unity 对非 ASCII 路径有风险。需要决定：把工程纳入仓库，还是把整个工作区迁到 ASCII 路径。

### 工程位置：已定（实测）

**结论：中文路径可用，工程放进仓库。**

测试方式（2026-12-06）：

1. 把工程源文件（Assets / Packages / ProjectSettings）复制到 `F:\文艺复兴游戏开发\NewEra`。
2. 批量模式打开：**265.8 s**（含重建 Library），退出码 0。
3. 打包 StandaloneWindows64：**147.2 s**，产物 **98.6 MB**，退出码 0。

两次都成功。日志里的报错都是批量模式的正常现象（无音频设备、无显卡、许可证客户端校验警告），不影响构建结果。

因此：

- 规范位置：`F:\文艺复兴游戏开发\NewEra`
- `NewEra/Library/` 已被 `.gitignore` 忽略（`**/[Ll]ibrary/` 规则命中）
- 入库文件 61 个、共 **0.23 MB**
- `F:\NewEra` 那份是测试前的副本，已不再是规范位置

**保留风险提示**：目前只验证了「打开」和「打包」两类操作。部分第三方插件、着色器编译器、外部工具链仍可能在非 ASCII 路径下出问题。若日后遇到无法解释的路径相关错误，第一嫌疑就是这里。

## 风险

1. **资产商店依赖陷阱**：买插件不等于有游戏，插件之间还会打架。原则：先用免费资源搭通闭环，再考虑付费。
2. **授权政策**：Unity 的收费条款这几年变动过，用之前核验当前版本，并记录在 `Decisions.md`。
3. **版本升级**：锁定 LTS，不跟 Tech Stream；升级前先备份工程。
4. **仍在 16 GB**：Unity 能跑，但同时开编辑器 + 浏览器 + 其他工具会吃力。加内存不是前提，仍然是性价比最高的一次硬件投入。

## 明确不做

- 不迁移任何 Godot 代码。
- 不安装 UE5（已下载的 215 MB 安装包可删除，引擎没下过）。
- 不买付费资产。
- 不删除 `LivingVillage/`。

---

## 附：本机安装实测记录（2026-12-06，DSH 执行）

这一节是踩坑记录，重装或换机器时照做可以少走弯路。

### 不需要管理员的安装

Unity Hub 与 Unity CLI 都以 **MSIX** 分发，可用 `Add-AppxPackage` 按用户安装，**不弹 UAC**：

| 组件 | 版本 | 包地址 |
| --- | --- | --- |
| Unity Hub | 4.0.2 | `https://public-cdn.cloud.unity3d.com/hub/prod/4.0.2/UnityHubSetup-4.0.2-x64.msix` |
| Unity CLI | 1.3.0 | `https://public-cdn.cloud.unity3d.com/hub/prod/cli/1.3.0/unity-windows-x64.msix` |

安装后 `unity` 命令可用（Windows 应用执行别名）。

### 编辑器下载的地域重定向（重要）

**未开 VPN 时，编辑器下载会失败**：

```
download.unity3d.com  →  302  →  download.unitychina.cn  →  404
```

Unity 按出口 IP 把请求重定向到中国镜像，而该镜像没有 Unity 6 系列（实测 `6000.3.30f1`、`6000.3.29f1`、`6000.3.28f1`、`6000.0.85f2` 全部 404）。Unity 中国站提供的是 2022.3.x 的 `t` 版本线，不是 Unity 6。

**解决办法：开启 VPN 后重试**。验证方法：

```powershell
curl.exe -sL -o NUL -r 0-1023 -w "%{http_code} %{url_effective}" `
  https://download.unity3d.com/download_unity/<changeset>/Windows64EditorInstaller/UnitySetup64-<version>.exe
```

返回 `206` 且 `url_effective` 仍是 `download.unity3d.com`，说明线路通了。

### Unity CLI 的两个坑

1. **不能在无终端的后台进程里跑**：后台调用会静默退出、退出码 0、什么也不下载。必须在真实控制台（终端会话）里执行。
2. **`--resume` 在缓存没有中断记录时会直接退出**，只打印一句「缓存中未找到中断的下载记录」。首次安装不要加 `--resume`。

### 实际参数

```powershell
unity install-path -s 'F:\Unity'
& '<UnityCLI 安装目录>\app\unity.exe' install 6000.3.29f1 -c 96d2fe17529c --yes --accept-eula --verbose
```

- 版本与 changeset 可从 `https://services.api.unity.com/unity/editor/release/v1/releases?stream=LTS&platform=WINDOWS&architecture=X86_64` 查得。
- 下载体积 3.9–4.2 GB，安装后约 8.4 GB。
- 实测速率约 660 KB/s（VPN 开启状态），预计 1.5–2 小时。
