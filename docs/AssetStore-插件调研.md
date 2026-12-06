# Unity Asset Store 插件与资源调研

- 日期：2026-12-06。
- 用途：为《新纪元》托斯卡纳垂直切片挑选可用的商店资源与工具。
- 预算前提：每月约 ¥100；优先免费，第一笔付费建议放在建筑资产上。
- **价格说明**：商店促销频繁，下表价格是我在 2026-12-06 抓取到的结果或已知参考价，**下单前必须以商品页为准**。标「需核实」的没有当场验证。

## 零、先看清一件事：商店不是第一选择

你们真正的短板是**建模质量**，而这件事商店能帮的有限：

- 商店的建筑包大多是「中世纪西欧通用」或「奇幻」，**没有托斯卡纳专用**，买来仍要改造。
- 商店的人物包风格差异极大，混用会明显穿帮。
- 买插件不等于有游戏，插件之间还会互相打架。

所以建议的顺序是：**先用免费工具把管线跑通，再为「结构」花钱，不为「风格」乱花钱。**

## 一、免费但必须装的（不是商店，是 Unity 官方包）

在 Unity 里用 **Package Manager → Unity Registry** 直接装，不花钱：

| 名称 | 用途 | 为什么必须 |
| --- | --- | --- |
| ProBuilder | 在编辑器里直接建/改模型 | 补门窗、台阶、院墙这类细节，比回 Blender 快 |
| Polybrush | 刷地形/顶点/贴图 | 土路、斜坡、墙面污渍 |
| Terrain Tools | 地形笔刷扩展 | 村庄依山而建的起伏 |
| Cinemachine | 第三人称相机 | 比手写相机稳，`CinemachineThirdPersonFollow` 开箱即用 |
| Input System | 输入 | 工程已经在用 |
| URP Samples | URP 官方示例 | 光照、后处理的参考配置 |
| TextMeshPro | 中文文本 | 提示、对话、UI |

**外部免费工具（不是商店）**：

| 名称 | 用途 | 备注 |
| --- | --- | --- |
| **Blender** | 建筑、人物、家具建模 | 免费；你们已经有 Blender 便携包在 `LivingVillage/tools/local` |
| **Mixamo**（Adobe） | 人形角色 + 大量动画 | 免费，需 Adobe 账号；动画可导出 FBX 进 Unity。是解决「人物动画」最快的路 |
| **Sketchfab 免费区** | 道具、家具 | 授权逐件不同，**必须逐件看许可** |

## 二、环境与建筑（最值得花的钱）

以下价格来自我 2026-12-06 抓到的商店搜索结果：

| 商品 | 价格 | 分类 | 适配度 | 备注 |
| --- | --- | --- | --- | --- |
| **Medieval Village (URP)** — DEXSOFT | $39.99 | 历史环境 | 中 | 明确标注 URP，省去管线转换；风格偏北欧/西欧，需改屋顶与墙面 |
| **Medieval Lakeside Town** — Leartes | $79.99（抓取时促销 **$40**） | 历史环境 | 中 | Leartes 写实度较高，适合做远景与氛围参考 |
| **Townsmith: Modular Medieval Town** | $79.99（促销 **$40**） | 模块化城镇 | 中 | 模块化拼接，适合快速出布局 |
| **Modular Medieval Village Kit** | $15 | 历史环境 | 中低 | 便宜、体量小，适合当补充件 |
| Fantasy / Haunted / Dreamscape Village 系列 | $39–150 | **奇幻** | **不建议** | 屋顶、结构、装饰都偏奇幻，与 15 世纪托斯卡纳不符 |

**我的判断**：如果要花第一笔钱，买 **Medieval Village (URP)**（$39.99）最稳——它是 URP 原生，省掉一次性管线转换；但**必须接受改造**：托斯卡纳需要红陶瓦、暖色石灰岩、更矮的房屋、木窗而非石窗。

**不建议**现在买任何「奇幻村庄」包，即使打折到 $20。风格一旦混进去，后面很难掰回来。

## 三、人物与动画

| 商品 | 价格 | 说明 |
| --- | --- | --- |
| **UMA 3**（Unity Multipurpose Avatar） | **免费** | 程序化人形系统，可换服装/体型/发型。优点：一个系统出多种 NPC。风险：学习曲线陡，URP 兼容性需在 6000.3 上实测，不要一上来就押注 |
| **Basic Motions FREE** — Kevin Iglesias | **免费** | 基础人形动作，配合 Mixamo 补齐 |
| **RPG Character Mecanim Animation Pack** | 需核实（约 $30–50） | 动作齐全，但风格偏游戏化 |
| **Magica Cloth 2** | $35（抓取时促销 **$17.50**） | 布料/头发物理。**现在不需要**——你们连人物都还没定，先别买 |

**建议路线**：Mixamo 出人形 + 动画 → 进 Blender 改服装与比例 → Unity 里用 Animator 组装。这条路线零成本，且能保证「四种职业角色」不是同一个模型换色。

## 四、系统类插件（按需，别一次买齐）

| 需求 | 建议 | 说明 |
| --- | --- | --- |
| 交互（IInteractable） | **自己写** | 需求很窄（门、井、椅子、拾取），买框架反而要迁就它的结构 |
| 存档 | 先自己写 JSON | 你们已经有版本化存档与迁移的经验；Easy Save 3 等付费方案等存档结构稳定后再说 |
| 对话 | 先做规则分支 | Dialogue System for Unity 很重，适合小说量大的项目；首版用不上 |
| 布娃娃/物理 | 先不买 | |
| 地形渲染（MicroSplat 等） | 先不买 | URP 自带地形足够撑首版 |
| 大型世界流式加载（Gaia / World Streamer） | **现在绝对不要买** | 与「战略地图 + 局部 3D」的设计冲突 |

## 五、三个必须先确认的问题

1. **区域与结算**：我抓到的商店页面来自 `assetstore-cdn-china`，环境标识 `location=CN`。这意味着你们可能走 **Unity 中国区商店**，价格、货币、发票与结算方式都可能与国际区不同。**买之前先确认账号区域**。
2. **授权与座位数**：Asset Store 标准授权通常按「席位」授予。你们是三个人协作，**同一资产是否需要买多份，必须看当前 EULA 原文**，不要凭印象。我有意没有在这里下结论。
3. **URP 兼容**：很多资产只支持 Built-in 或 HDRP。买之前看商品页的「Supported Unity versions / Render pipeline」，**只买明确写 URP 的**。

## 六、推荐的最小采购清单

如果只花一笔钱，按这个顺序：

1. **$0**：ProBuilder + Polybrush + Terrain Tools + Cinemachine + Mixamo + Blender —— 先把村庄和人物的「结构」做出来。
2. **$39.99**：`Medieval Village (URP)`，作为建筑体量与材质的起点，然后按托斯卡纳特征改造（红陶瓦、暖石墙、木窗、更矮的层高）。
3. **之后再看**：动画包、布料、存档框架——等垂直切片跑通、确认缺什么再买。

合计约 **$40**，约合 ¥290，相当于三个月的预算，一次性投入。

## 七、我没有做的事

- 没有登录商店，没有加购物车、没有下载任何资源。
- 没有验证 `Medieval Village (URP)` 在 Unity 6000.3 + URP 下的实际导入效果。
- 商品页对抓取有拦截，多数价格只能确认到「搜索结果里的那个值」，**促销价随时变化**。
- 没有核对每个资产的 EULA 原文（座位数、二次分发、商业使用）。

以上四项中，**第 2 和第 4 项在花钱前必须补上**。

## 八、入口链接（2026-12-06 逐个验证过标题，均可打开）

### 商店商品

| 商品 | 价格 | 链接 |
| --- | --- | --- |
| Medieval Village (URP) — DEXSOFT | $39.99 | https://assetstore.unity.com/packages/3d/environments/historic/medieval-village-urp-368166 |
| Medieval Lakeside Town — Leartes | $79.99（促销 $40） | https://assetstore.unity.com/packages/3d/environments/medieval-lakeside-town-338476 |
| Townsmith: Modular Medieval Town | $79.99（促销 $40） | https://assetstore.unity.com/packages/3d/environments/fantasy/townsmith-modular-medieval-town-355790 |
| Modular Medieval Village Kit | $15 | https://assetstore.unity.com/packages/3d/environments/historic/modular-medieval-village-kit-410014 |
| UMA 3（免费） | $0 | https://assetstore.unity.com/packages/3d/characters/uma-3-35611 |
| Magica Cloth 2 | $35（促销 $17.50） | https://assetstore.unity.com/packages/tools/physics/magica-cloth-2-242307 |

### 商店搜索（自己挑时用）

- 中世纪村庄：https://assetstore.unity.com/search?q=medieval%20village
- 意大利村庄：https://assetstore.unity.com/search?q=italian%20village
- 托斯卡纳：https://assetstore.unity.com/search?q=tuscany
- 人形动画：https://assetstore.unity.com/search?q=humanoid%20animation
- 角色创建：https://assetstore.unity.com/search?q=character%20creator

### 非商店入口

- Mixamo（免费人形与动画）：https://www.mixamo.com
- Blender 下载：https://www.blender.org/download/
- Unity 官方包：编辑器内 **Window → Package Manager → 左上角选 “Unity Registry” → 搜索** `ProBuilder` / `Polybrush` / `Terrain Tools` / `Cinemachine` / `Input System` / `TextMeshPro`。

打开商店前先登录，并确认账号在**国际区还是中国区**——结算与价格可能不同。
