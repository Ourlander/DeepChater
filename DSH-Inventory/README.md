# DSH-Inventory 交付索引

本目录存放 `ENG-INVENTORY` 任务线的分批交付报告。范围与边界以《先读我-物品与制作工程任务书.md》
和《GitHub与异地工程交付协议.md》为准；本索引不重复这两份文件的规定。

## 批次

| 批次 | 内容 | 状态 | 报告 |
| --- | --- | --- | --- |
| IC-B001 | 纯核心（物品/库存/转移/即时制作/去重/快照）+ 自测 + CLI 演示 | 已实现并自测通过，**等待审查** | `IC-B001-交付报告.md`、`IC-B001-测试记录.md`、`IC-B001-运行日志.txt` |
| IC-B002 | 独立 Unity 桥接、ScriptableObject 物品/配方、背包与制作开发 UI、自己的测试场景 | 未开始（需 Unity） | — |
| IC-B003 | 容器与简单交易（资金 + 容量同时校验，原子失败回滚） | 未开始 | — |
| IC-B004 | 一条可中断工序的最小状态机（预留/消耗/在制品/取消返还/恢复） | 未开始 | — |

按任务书：最多两批未收到审查即转修订与边界测试，不继续扩大功能。

## 代码位置

| 路径 | 说明 |
| --- | --- |
| `Assets/NewEra/Modules/InventoryCrafting/Runtime/Core/` | 纯核心源码（Unity 与 .NET 共用同一份），asmdef 无引擎引用 |
| `tools/inventory-crafting/` | .NET 工程、自测、CLI 演示、构建脚本；README 见该目录 |
| `docs/异地交付/DSH-Inventory/` | 本目录：报告、测试记录、运行日志 |

## 本批次对仓库的改动边界

- 只新增了任务书 §2 允许的三处路径；未修改 `VillageState`/`VillageSave`、主场景、模型、
  交互接口、`Packages`、`ProjectSettings`、他人代码或根规则。
- 未提供 `.meta`：本机无 Unity，不伪造 GUID；由集成方导入时生成（公共父目录 meta 由 Codex 创建）。
- 未生成 `bin/obj`、无构建产物、无凭据、无个人目录路径。

## GitHub 状态（如实记录）

- 主仓库：`https://github.com/Ourlander/DeepChater.git`
- 本机网络：`github.com` / `api.github.com` 不可达（连接重置/超时）；本机**未安装 git**。
- 因此：**没有基线 SHA、没有提交、没有分支、没有 PR、没有 bundle**。
- 交付方式：离线交付树（目录结构已按目标仓库布局），由具备 git 与网络的环境按
  `IC-B001-交付报告.md` 第 3 节的命令提交；本模块不声称已上传。

## 审核时建议先看

1. `tools/inventory-crafting/README.md` 第 4、6、7 节：不变量、去重边界、快照与恢复规则。
2. `Assets/.../Core/Session/InventorySession.Commands.cs`：原子性（副本校验 → 整体提交）如何实现。
3. `IC-B001-测试记录.md` 第 2 节：任务书点名风险与断言的对应关系。