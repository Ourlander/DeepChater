# UE5 迁移方案

- 决策：2026-12-06 用户确认走**长期商业路线**（5–8 年、未来扩编），因此选定 **Unreal Engine 5** 作为目标引擎。
- 前提：迁移不是"今天把工程搬过去"，而是**先用 1–2 周验证工具链能在这台机器上稳定运转**。验证不通过就重新评估，不硬上。
- 现状：`LivingVillage/`（Godot 4.x，约 6500 行、7 套测试）**冻结保留**，只读、不再加功能，作为设计参考。

## 阶段 0：环境准备

### 磁盘规划（本机实测：C 剩 51.6 GB，D 剩 53 GB，F 剩 222.2 GB）

**全部装到 F 盘，C 盘不碰。**

| 内容 | 建议路径 | 预计占用 |
| --- | --- | --- |
| Epic Games Launcher | `F:\Epic\Launcher` | ~1 GB |
| Unreal Engine 5.x | `F:\Epic\UE_5.x` | 50–60 GB |
| Visual Studio 2022 | `F:\VS2022` | 20–40 GB |
| DDC（派生数据缓存） | `F:\Epic\DDC` | 20–60 GB，随项目增长 |
| 工程 | `F:\文艺复兴游戏开发\NewEra` | 另计 |

DDC 默认在 `C:\Users\<用户>\AppData\Local\UnrealEngine\Common\DerivedDataCache`，**必须改**，否则 C 盘很快见底。

### 需要用户本人完成的步骤

1. 安装 Epic Games Launcher，登录 Epic 账号（我无法代登录）。
2. 在 Launcher 里安装 UE5，按上表改安装路径。
3. 安装 Visual Studio 2022 社区版，勾选「使用 C++ 的游戏开发」与「.NET 桌面开发」，改路径到 F 盘。

## 阶段 1：上手验证（1–2 周，硬门槛）

### 必须全部通过

| # | 验收项 | 记录方式 |
| --- | --- | --- |
| 1 | 新建 Third Person 模板工程，编辑器能打开并 PIE 运行 | 截图 + 工程路径 |
| 2 | 记录编辑器冷启动时间 | 秒表，连续三次取中位 |
| 3 | 记录一次蓝图改动到看到效果的时间 | 例如改移动速度 |
| 4 | 默认关卡 1080p 稳定 60 FPS | `stat fps` / `stat unit` |
| 5 | 用 AI 独立改一处蓝图并验证生效 | 改了什么、结果如何 |
| 6 | 打一次 Development 包 | 耗时 + 产物大小 |
| 7 | 提交一次 Git（含 LFS）并推送到 DeepChater | 提交哈希 |

### 止损条件（任一成立就停下来重新评估）

- 单次编辑器启动超过 5 分钟，且调配置无法改善。
- 三个人里有人无法让模板跑起来。
- 每周可用时间中，工具链占用超过一半。
- 打包失败且 2 天内无法定位原因。

**止损不等于放弃 UE5。** 意思是：先弄清是哪一环卡住（硬件、网络、账号、配置），再决定是换机器、换安装方式，还是退回更小的技术目标。

## 阶段 2：工程建立

- 目录：`F:\文艺复兴游戏开发\NewEra\`，与 `LivingVillage/` 并列。
- 仓库：仍是 `Ourlander/DeepChater`，LFS 已启用。
- 追加 `.gitattributes` 规则：`*.uasset`、`*.umap`、`*.ubulk`、`*.upk` 走 LFS。
- **不入库**：`Binaries/`、`Intermediate/`、`Saved/`、`DerivedDataCache/`。
- 文档（对应 `工程说明:2667–2678`）：`GDD.md`、`TECH_ARCHITECTURE.md`、`DATA_SCHEMA.md`、`ROADMAP.md`、`AI_RULES.md`。

## 阶段 3：把 Godot 期间的设计资产迁过来

迁的不是代码，是结论：

| 资产 | 去向 |
| --- | --- |
| 世界状态分层（clock / world / map / travel / player / buildings / scene） | `DATA_SCHEMA.md` |
| 版本化存档：先完整校验再恢复、临时文件替换、未知版本拒绝 | `SaveGame` 子系统的设计约束 |
| 数据外置 + 启动时结构校验 | Data Asset / Data Table 的校验流程 |
| 守恒不变量（金额、材料、经验必须对得上） | 自动化测试用例 |
| 首切片 S0–S4 拆分与验收标准 | `ROADMAP.md` |
| `docs/资料库/` | 直接可用，与引擎无关 |

## 阶段 4：首切片在 UE 里的对应

| 原 Godot 计划 | UE5 对应 |
| --- | --- |
| 战略地图 `Control` | UMG 界面 + 道路图数据（Data Table） |
| `travel.gd` | `UGameInstanceSubsystem`（旅行、时间、事件） |
| 3D 村庄 `.tscn` | 独立 Level（`LV_Village`） |
| `SceneManager` autoload | GameMode / GameInstance + `OpenLevel` |
| 建筑 JSON（定义/配方/实例） | 三个 Primary Data Asset + 运行时 Struct |
| 存档 JSON | `SaveGame` + 自定义序列化 + 版本迁移 |

## 风险

1. **工具链吃掉时间**——最大的风险，也是阶段 1 存在的唯一理由。
2. **资产管线未建立就大量产资产**——先定美术规范再动手。
3. **`.uasset` 不能合并**：两个人改同一资产就会锁死。必须一人一个 Level / 模块。
4. **二进制仓库膨胀**：LFS 只能缓解，不能根治；定期检查 `.git` 大小。

## 明确不做

- 验证期内不迁移任何代码，不重写 Godot 工程。
- 不删除 `LivingVillage/`。
- 不购买付费资产或插件。
