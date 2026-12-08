# VILLAGE-PLAY1 / 2026-12-08

用户批准以既有村庄为游戏起点，持续开发到北京时间07:30。本记录增量更新，不表示整段工作已结束。

## 第一轮

新增 `Assets/NewEra/Village/Stories/`：委托与探索记录状态、交谈/记事、菜单、运行验收；新增 `Assets/NewEra/Editor/VillageStoriesBuild.cs`。修改村庄现有状态/会话/玩家/交互/拾取脚本、扩展场景生成器及扩展场景。原模型、原村庄场景、DSH模块与Godot未修改。

- 铁匠可选委托，告辞不接也可照常交易。接取后新的供货才计入，完成仅一次信任+1，不额外重复发钱。
- 基础村民交谈、打听地方、J记事、两处自发发现。对白为本轮原创占位内容，未冒称已适配Gemini包。
- 拾取使用现有IInteractable，与门/NPC/设施共用单一焦点；范围候选满时扩容避免密集建筑漏交互。
- Esc菜单、背包/交谈状态协调；读档取消建造预览、退出座位。门开关通过场景实例稳定ID持久化，旧v1存档仍兼容。
- 存档新增字段在读取前校验，拒绝重复门ID、非法关系数值、重复发现；无效读取不污染已有状态。

## 已实测

Unity6.3 `VillageStoriesBuild.Test -villageStoriesAcceptance`：
`Logs/VillageStories/unity-session-save2.log`通过交谈距离、拒绝/告辞、统一拾取、无委托交易、接受/早交付拒绝、奖励幂等、发现ID、新旧存档、场景门ID、开关姿态、会话恢复门与故事等检查。

整村通行回归 `VillageExpansionBuild.Play -expansionAcceptance`：
`Logs/VillageStories/expansion-regression.log` -> 6路线116.8498米、水井、经济存档、9座位通过。

Windows第一轮构建/运行：
`Logs/VillageStories/build-interaction.log`构建314385076字节成功；
`standalone-interaction.log`通过当时版本委托/统一拾取/存档检查。此构建早于门持久化后续修改，不能作为最新代码运行验收，待重新构建。

## 问题与修复

- 测试首次将所有供货设施假定为唯一，发现原场景另有入口，改为明确扩展场景服务ID。
- Prefab实例属性需记录override，门ID首次未落盘，修复并重开验证通过。
- 批处理WaitForEndOfFrame不能可靠收尾，编辑器改用相机RenderTexture截图。
- 隐藏独立窗口的屏幕截图为黑，未当作有效画面；相机世界截图正常，尚需可见窗口UI复验。

## 当前边界

非最终美术/动画质量验收，NPC仍为原始日程与简化角色；新委托内容较少。没有完整背包交易界面或历史模拟；未引入缺源码的DSH交付。没有Git提交推送。长任务仍进行中，持续更新。

## 01:35 后续轮次

- `unity-places.log`编辑器运行通过，含告示不自动接任务、床铺休息、交易确认/取消。
- `build-places.log`最新构建成功，314400676字节；`visible-capture.log`独立程序回归通过。
- `tools/village/capture_playability.py`实际前台窗口截图六张，含鼠标点击问路/告辞前后变化；`visible-results.json`记录1280×800非空像素结果。不是隐藏窗口黑图。
- 当前追加修改范围 `Village/VillagerRoutine.cs`：只修正菜单暂停与村民模拟一致性，不改DSH代码或角色资产。
- 下一轮修正菜单下精力仍下降、NPC仍移动的问题，缓存交互扫描引用并几何扩容，新增模拟暂停/恢复和非法时间增量测试；这些后续改动尚待新一轮Unity验证。

## 01:53 导航与UI实测

- 菜单统一冻结时钟/精力/NPC移动，恢复后继续；非法模拟增量拒绝。`unity-pause.log`通过。
- 使用现有Unity内置AI模块烘焙218个物理来源，新增 `VillageNavigation.cs`/`.asset`；动态门不作为静态障碍烘焙，闭门时仍受CharacterController实体碰撞，尚未实现NPC自主开门。
- `unity-resident-walk2.log`：三名NPC九个住处/工作点/广场目标完整路径通过；铁匠实走16.72米到广场，余距0.192米，每步位移限值、菜单停步、交谈打断通过。测试是受控模拟步进，不冒称长时间整日人工游玩。
- 导航第一轮暴露NavMeshPath不可字段初始化，已移至Awake；保留失败日志。另一次Unity启动遇到其他参与者Fortification批处理占用，未终止对方，等其完成后重试通过。
- 新增 `VillageGui.cs`统一深灰绿高遮盖面板及按钮，提升室外背景上的文字可读性。
- `build-navigation-ui.log` Windows构建成功314619351字节；`visible-capture.log`前台1280×800通过；`visible-capture-800x600.log`小窗口通过，含真实点击问路/告辞、供货不足反馈与离开。
- `service-confirmed-800x600.png`已肉眼检查：不足材料不扣钱，面板/文本/按钮无越界。`visible-results-800x600.json`保存8张非空图指标。
- `capture_playability.py`现在按按钮实际像素位置点击，支持指定窗口大小，不再依赖固定按钮Y坐标。

## 02:05 自由摆放与物品状态

- 新增 `VillageResourceDrops.cs`：从背包放下木材/食物，检查前方遮挡、落点坡度与空间；复用已有物品Mesh/材质，不复制VillageItem身份。通过统一焦点拾回。
- 新存档字段支持地面物品，旧档缺字段仍兼容。`unity-drop-atomic.log`通过实际会话保存/恢复、拾回一次、非法位置、重复ID、背包/地面数量重复的原子拒绝。
- 新增 `VillageShelterUse.cs`，自己的遮棚可近距离收起返还三份材料；重复/远距收起拒绝。补足建造占用材料的存档守恒校验，避免收起被篡改建筑刷材料。
- `unity-shelter-packing2.log`通过自由选址、不依赖委托、建造扣材料、近距回收一次；这部分尚待最新独立程序构建。
- 实际农地发现点改为原场景东侧田地(25,47)，不再把牲口棚当作农地。记事不提前暴露未接受的铁匠委托。
- 最新`expansion-navigation-regression.log`六路线116.8498米/水井/九座位/经济存档通过。

## 02:27 资产与持久化第二轮

- 新原创Blender脚本`build_player_shelter.py`和`.blend`，生成木杆/绑绳/带厚度与缝线布面的遮棚，13524源顶点/3228面，FBX/Prefab导入。扩展村庄使用Mesh，原场景保留旧后备结构，未修改旧场景。
- 首次导入缩放100倍错误由尺寸断言发现，修正globalScale=1；`unity-shelter-visual.log`通过，实机相机图`shelter-world.png`肉眼检查。
- 新`VillageResidentSave.cs`保存村民位置/朝向；`unity-resident-save.log`验证会话恢复与重复NPC ID拒绝。旧档无NPC字段不报错。
- 新`VillageDaylight.cs`让太阳、环境光、天空曝光随现有村庄时钟变化；运行时克隆天空材质，不污染源资产；日夜测试与两张场景图通过。夜间为游戏可读性提亮，不是天文模拟。
- 保存失败返回false；退出确认仅成功保存后退出。`unity-save-exit-night.log`包含无效目标路径失败报告测试。
- `unity-smooth-residents.log`检查通过：近NPC改为逐帧移动，远NPC低频；修正拐点容差不一致和无路时逐帧重算问题。铁匠实走到广场仍通过。
- `build-drops-shelter.log`构建317458476字节成功，30分钟独立程序持续运行中，日志`soak-30min.log`；它早于NPC持久化/昼夜/平滑后续代码，不能代替这些新代码的独立程序验收。

## 02:48 长运行及寄存

- 第一轮`soak-30min.log`完成1800秒/60次存读档，托管内存采样最大增长430080字节，进程正常退出；不是画面帧率结果（隐藏批处理无帧率限制，710万帧不代表可见FPS）。
- 最新构建`build-storage-ui2.log`成功317476124字节，启动第二轮3600秒测试`soak-current-60min.log`，本轮限60帧且包含新日程/持久化/昼夜。
- 村民日程改为住宅、集市、铁匠铺、酒馆二层与广场真实地点。`unity-home-walk.log`三NPC回家及返工实际碰撞步进通过，守卫到达2.91米上层；初始不可达住宅点已换到测试可达的共同住宅，没有移除失败日志。
- `VillageStorageState.cs`为三个既有箱子加玩家寄存，不声称产权/犯罪系统。`unity-storage.log`验证真实转移、会话保存、重复材料拒绝、空存取/未知ID/关闭后操作拒绝。
- 最新800×600前台实测真实木材存入与取出，`storage-deposited-800x600.png`箱内1/行囊0已肉眼核对。
- 村民可近距打开行进前方的门（不穿墙、不远程开门），`unity-npc-door.log`通过；门由NPC改变后仍沿用统一存档。
- `unity-footings.log`增加建造四脚地面高差检查，与预览共用，避免悬空遮棚；忽略触发器落点。全套回归通过，后续构建仍待同步。

## 03:00 真实键盘验收

- 新`VillageInputAcceptance.cs`/`check_live_controls.py`，正常Update/Input路径启动，不设置Testing；只向本项目自己的前台窗口发送键，结束F10退出，不改真实存档。
- `live-controls.log`实测步行+Shift奔跑8.877米；Tab背包/Esc关闭/Esc菜单/J记事/建造B/QE旋转切换通过。
- 截图发现FBX轴向被预览根旋转覆盖，已加外层根节点保留导入校正；`live-placement.png`再次肉眼检查直立遮棚，新增预览高度断言避免回归。
- `build-preview-axis.log`构建成功317481527字节；此版比3600秒持续运行版多四脚落点与预览轴向修复，后续仍需完整回归。

## 03:35 配方及混合边界

- 三段职业闲谈作为可编辑`VillageConversationTopics.asset`落地，注明Gemini节点来源；是改编文本，不是执行其104段对话/四任务的条件效果。
- 木桩配方由铁匠独立教会，不需供货委托；一木材制一桩、两桩可复用于遮棚拉绳，加固营地休息额外5精力，收起回收木桩。普通地面休息与基础遮棚仍不要求此配方。
- 木桩与拉绳由同一Blender脚本生成`CampAnchors.blend/.fbx/.prefab`；`anchored-camp-world.png`实机肉眼检查，已消除取消预览后同帧残留的绿色模型。
- `unity-recipe-world.log`/`unity-camp-comfort.log`学习、制作扣料、具象设施、存档、回收、舒适度通过。
- `VillageStateBoundaryAcceptance`将建筑、成品、箱内、地面、交易混合，15种非法变体读档均原子拒绝，`unity-latest-mixed.log`通过。
- `build-recipe-menus.log`构建317656544字节，最新真实键盘闭环`live-controls.log`10.939米通过（真实E采集三份→鼠标建造→Esc取消→近处收起）；800×600 UI截图11张通过。
- `Codex-VILLAGE-PLAY1-试玩说明.md`提供入口、键位、可选玩法和真实边界，尚非最终交付。
- 3600秒测试仍在进行，已记录90多次存读档无异常；其构建早于配方与后续预览修改，不冒称覆盖最新全代码。
