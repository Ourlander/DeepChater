# DSH-Tools / TOOL-002 鍥炴墽

浠诲姟锛歂ewEra Professional Modeling Toolkit锛圔lender 4.5 涓撲笟寤烘ā鎻掍欢锛? 
璐熻矗浜猴細DSH-Tools  
鎺ュ崟/瀹屾垚锛?026-12-07  
鐘舵€侊細**V1.0 宸插畨瑁呰繍琛屻€佺敓鎴愬苟瀵煎叆 Unity 瀵圭収璧勪骇锛涗粛鍒楁槑鏈揪 Codex 姘村钩椤癸紝涓嶅甯冨叏闈㈡浛浠?Codex**

## 1. 鑼冨洿涓庣粨璁?
- 鍙啓 `tools/pro-modeling-toolkit/**`銆乣Logs/ModelingToolkit/**`銆乣Assets/NewEra/Tools/ProModelingToolkit/**`锛涙病鏈夋敼 `tools/village/**`銆丆odex 鐜版湁妯″瀷銆乁nity 鍦烘櫙/Prefab/鍏叡鎺ュ彛銆丳ackages/ProjectSettings銆?- 鎻掍欢浠ｇ爜绾?5k 琛岋紱涓嶆槸鍥哄畾妯℃澘鐢熸垚鍣細鐢熸垚鐪熷疄缃戞牸/UV/鏉愯川妲?淇敼鍣紝鏀寔閲嶅缓銆佸彉浣撱€丩OD銆佺鎾炪€侀獙璇併€佸鍑恒€?- 宸茬敤 ZIP 瀹夎鍒?Blender 4.5.3 骞跺疄闄呰繍琛?`bpy.ops.newera.*`锛屽鍑?FBX/绾圭悊/LOD/纰版挒锛涘凡瀵煎叆 Unity 6.3 骞舵覆鏌?10 寮犳埅鍥撅紙鍚潗璐ㄥ钩鏉胯瘖鏂浘涓庡煄甯傛ā鏉匡級銆?- **鏈揪鍒?Codex 鍏ㄩ儴璐ㄩ噺**锛氱煶澧欒鍒欐€с€佺煶鐏伴鍖栧眰銆佸鍏疯繎鏅湪绾?绔潰銆佸眿椤剁摝鍙ｆ敹杈广€佹﹦姒勬爲鍐犺嚜鐒跺害銆侀洉鍒?楂樹綆妯?bake銆乁nity 鑷姩鏉愯川浠嶆湁宸窛锛涜琛ㄨ README 绗?5 鑺傚拰 `benchmark/瀵规瘮瀹為獙.md`銆?
## 2. 浜や粯鐗?
| 浜や粯 | 璺緞 |
| --- | --- |
| 鍙畨瑁呮彃浠?ZIP | `dist/NewEra_Professional_Modeling_Toolkit-1.0.0.zip` |
| 瀹屾暣婧愮爜 ZIP | `dist/NewEra_Professional_Modeling_Toolkit-1.0.0-Source.zip` |
| 婧愮爜 | `tools/pro-modeling-toolkit/newera_modeling_toolkit/` |
| 浣跨敤璇存槑 | `tools/pro-modeling-toolkit/浣跨敤璇存槑.md` |
| 鎶€鏈?璐ㄩ噺璇存槑 | `tools/pro-modeling-toolkit/README.md` |
| 瀵圭収瀹為獙 | `tools/pro-modeling-toolkit/benchmark/瀵规瘮瀹為獙.md` |
| 妯″瀷锛團BX/LOD/Collision/blend/manifest锛?| `dist/models/<TuscanHouse|Tavern|FurnitureSet|OliveTree|DoorWindow>/` |
| 绾圭悊 | `dist/models/Textures/` |
| Blender/Unity/Compare 鎴浘 | `dist/screenshots/` |
| 鍘熷鏃ュ織涓庝腑闂磋瘉鎹?| `Logs/ModelingToolkit/` |
| Unity 瀵煎叆鑴氭湰/鏉愯川/棰勫埗浠?鍦烘櫙 | `Assets/NewEra/Tools/ProModelingToolkit/` |

鍏抽敭婧愮爜锛歚core.py`锛圡eshBuilder/UV/瀵硅薄锛夈€乣materials.py`锛圥BR 鍥惧儚锛夈€乣architecture.py`锛堝/灞嬮《/妗佹灦/妤兼/鐑熷洷/鐐夛級銆乣openings.py`锛堥棬/绐楋級銆乣furniture.py`銆乣vegetation.py`銆乣detail.py`锛圠OD/纰版挒/楠岃瘉锛夈€乣export.py`銆乣operators.py`銆乣ui.py`銆乣properties.py`銆?
## 3. 瀹為檯娴嬭瘯

### 3.1 ZIP 瀹夎涓庤繍琛岋紙Blender 4.5.3锛?
```python
bpy.ops.preferences.addon_install(filepath=r"F:\鏂囪壓澶嶅叴娓告垙寮€鍙慭dist\NewEra_Professional_Modeling_Toolkit-1.0.0.zip")
bpy.ops.preferences.addon_enable(module="newera_modeling_toolkit")
bpy.context.scene.newera.export_dir = ...
bpy.ops.newera.build_house(asset_id="InstalledFinalHouse", seed=1503)
bpy.ops.newera.validate_asset()
bpy.ops.newera.build_door(asset_id="InstalledFinalDoor", seed=6)
bpy.ops.newera.export_asset(folder=..., generate_lods=True, generate_collision=True)
```

瀹為檯缁撴灉锛歚ENABLE {'FINISHED'}`銆乣HOUSE {'FINISHED'}` 120 objects / 117,804 source tris銆乣VALIDATE {'FINISHED'}`锛? errors, 32 warnings锛夈€侀棬閲嶅缓銆丩OD1/LOD2/Collision FBX 瀵煎嚭鍧囧畬鎴愶紱`INSTALL_FINAL_PASS`銆傛棩蹇?`Logs/modeling-toolkit-install-final.log`銆?
### 3.2 浜旈」璧勪骇鐢熸垚涓庢覆鏌?
Blender 4.5.3锛孍EVEE Next锛孉gX锛?280脳960锛岀粺涓€澶╁厜/琛ュ厜/鍦伴潰銆傚懡浠わ細

```powershell
& "LivingVillage\tools\local\blender-4.5.3-windows-x64\blender.exe" --background --factory-startup --python-exit-code 1 --python "tools\pro-modeling-toolkit\benchmark\run_asset.py" -- house
# ... tavern / furniture / olive / doorwindow
```

| 璧勪骇 | 婧愬璞?涓夎闈?| 瀵煎嚭 FBX 涓夎闈?| 楠岃瘉 | 娓叉煋 |
| --- | --- | ---: | --- | --- |
| 浣忓畢 | 112 / 109,678 | 355,666 | pass, 0 errors | hero/interior |
| 閰掗 | 100 / 112,872 | 370,652 | pass | hero |
| 瀹跺叿 | 9 / 4,256 | 24,968 | pass | hero/detail |
| 姗勬鏍?| 2 / 261,976 | 343,176 | pass | hero/detail |
| 闂?绐?| 5 / 744 | 3,780 + 2,708 | pass | hero/door detail |

- 瀵煎嚭 FBX 鍚祵鍏ョ汗鐞嗭紱姣忎釜璧勪骇鍙︽湁 `_LOD1/_LOD2.fbx` 涓?`_Collision.fbx`锛堥棬/瀹跺叿绛夊皬璧勪骇涔熸湁锛夈€?- 楠岃瘉鏃犻€€鍖栭潰锛涢潪娴佸舰浜ゅ彔/钖勫３杈圭晫褰掍负 warning锛堣閰嶄綋鐩镐氦銆佺摝鐗?鍙剁墖寮€鏀捐竟锛夛紝**涓嶅啋鍏呭叏娴佸舰**銆?- 鏋勫缓鏃堕棿锛堝惈棣栨 1024 绾圭悊鐢熸垚锛夌害 10鈥?3 s锛涚函鍑犱綍鏋勫缓绾?1.5鈥?0 s銆?
### 3.3 Codex 瀵圭収

Codex 涓嶆槸鏈細璇濆彲璋冪敤鐨勫伐鍏枫€傚熀绾跨敤 Codex **宸蹭氦浠樿祫浜?*锛?`Farmhouse.blend/.fbx`銆乣TuscanTavern.blend/.fbx`銆乣InteriorKit/*.blend`銆丗armhouse DoorLeaf锛岀浉鍚?Blender/鐏厜/鐩告満/鍦伴潰閲嶆柊娓叉煋锛涙彃浠剁敤 ZIP 瀹夎鍚庣殑 operator 鐢熸垚銆傛病鏈夐檷浣?Codex 鍩哄噯鎴栦吉閫?Codex 杈撳嚭銆?
瀵煎嚭 FBX 瀵圭収锛氫綇瀹?355,666 vs 94,370锛涢厭棣?370,652 vs 82,140锛涘鍏?24,968 vs 13,188锛涢棬 3,780 vs 3,896锛涚獥 2,708 vs 鏃犵嫭绔?Codex 鍩虹嚎锛涙﹦姒勬爲 343,176 vs 鏃?field_tree 200,000锛堥潪 Codex锛夈€?瑙嗚缁撹锛氭彃浠剁粨鏋?鏋勪欢鏇村畬鏁淬€佸彲缂栬緫鎬ф洿寮猴紱Codex 鐨勬姽鐏?椋庡寲涓庢湪鏉愯繎鏅洿鑷劧銆傝瑙?`benchmark/瀵规瘮瀹為獙.md` 鍜?`dist/screenshots/compare-*.png`銆?
### 3.4 Unity 6.3 瀵煎叆

```powershell
& "F:\Unity\6000.3.29f1\Editor\Unity.exe" -batchmode -quit -projectPath "F:\鏂囪壓澶嶅叴娓告垙寮€鍙? -executeMethod ProModelingToolkitBenchmark.Run -logFile "Logs\ModelingToolkit\Unity\unity-benchmark5.log"
```

瀹為檯缁撴灉锛? 涓?FBX 鍏ㄩ儴瀵煎叆锛?20/105/9/2/1/4 + 鍩庡競妯℃澘 84/138 renderers锛屼笁瑙掗潰涓?Blender FBX 璁℃暟涓€鑷达紱URP 鏉愯川銆侀鍒朵欢銆佸満鏅拰 10 寮犳埅鍥剧敓鎴愶紙鍚潗璐ㄥ钩鏉胯瘖鏂浘涓庡煄甯傛ā鏉匡級锛沗PRO_MODELING_UNITY_PASS`锛岄€€鍑虹爜 0銆傛埅鍥?`Logs/ModelingToolkit/Unity/unity-*.png`锛堝彟澶嶅埗鍒?`dist/screenshots/`锛夈€?
宸茬煡 Unity 瑙嗚闂锛氱煶澧?鐡﹂潰鍋忕伆銆佹硶绾垮鑷寸櫧鑹查珮鍏夌偣锛岀摝鍙ｄ粛鏈変寒杈癸紱涓嶆槸 Unity 瀵煎叆澶辫触锛岃€屾槸鏉愯川/鏀惰竟浠嶉渶缁х画鎵撶（銆?
## 4. 宸插疄鐜帮紙鎽樿锛?
- 澧欎綋闂悎澹?+ 鐪熷疄娲炲彛 + 姣涚煶/鎶圭伆 + 鐭虫/绐楀彴/杩囨锛涚嫭绔嬬煶鏂欍€?- 鍙屽潯灞嬮《锛氭そ/妾?鑴?鏈涙澘/杩炵画娣辫壊鍨眰/鏇查潰 coppi/鑴婄摝/灏佹獝/灞卞鍖呰竟锛涙纭湞鍚戞湪妗佹灦銆?- 闂?绐楃湡瀹炵粍浠讹紙闂ㄦ墖/閾伴摼鍘熺偣/閾佺畭/闂ㄧ幆锛涚獥妗?鏍兼潯/鐜荤拑/绐楀彴/鐧惧彾锛夈€?- 鐭虫/骞冲彴銆佺┖蹇冪儫鍥便€佸鐐夈€?- 涓ゅ眰浣忓畢/閰掗缁勫悎锛氬閮ㄧ煶姊€佸悗寤?闃冲彴銆佸唴閮ㄦゼ鏉?姊併€佸鍏?闂ㄧ獥銆?- 9 浠跺鍏峰甫姒?閿€/閾佷欢锛涙﹦姒勬爲閫掑綊鍒嗘灊+鐙珛鍙剁墖锛涙煆鏍?鐏屾湪/鍦板舰銆?- Metric UV銆佹湪绾规柟鍚戙€佺摝鑹插矝鍙樺寲锛涚▼搴忓寲 PBR 鍥撅紱閲嶅缓/鍙樹綋锛汱OD/纰版挒/楠岃瘉/JSON/manifest锛沀nity 瀵煎嚭銆?- 渚ф爮 UI銆佽彍鍗曘€佸畨瑁?鍚敤銆?
## 5. 鏈畬鎴?宸窛锛堟寜鐢ㄦ埛瑕佹眰濡傚疄鍒楀嚭锛?
1. 鐭虫潗杞粨/鐮岀瓚鑺傚浠嶈鍒欙紝缂哄皯 Codex 绾т笉瑙勫垯姣涚煶銆佺己瑙掋€佹繁鐮傛祮妲姐€?2. 缂哄皯 Codex 寮忕煶鐏版畫鐣?姹℃笉閬僵/灞€閮ㄥ墺钀姐€?3. 瀹跺叿鏈ㄧ汗/绔潰/鍋氭棫涓嶈冻锛涙煖鏋跺亸鏉垮紡銆?4. 灞嬮《杈圭紭/鐡﹀彛鏈変寒杈规垨灏忕紳锛沀nity 鐭?鐡︾櫧鐐归珮鍏夈€?5. 姗勬鏍戝啝褰㈠潎鍖€銆佸彾鐗囧崱鐗囨劅锛涙病鏈?Codex 姗勬鏍戝熀绾裤€?6. 鏃犵嫭绔?Codex 绐楀熀绾匡紱鐜荤拑 Unity 琛ㄧ幇鍋忎笉閫忔槑銆?7. 鏃犻洉鍒汇€侀珮妯♀啋浣庢ā bake銆佹寮忔€ц兘棰勭畻锛堜綇瀹?41.6 涓?閰掗 45.2 涓囦笁瑙掗潰锛夈€?8. Unity 鏉愯川鐢?benchmark 鑴氭湰鐢熸垚锛屽皻鏈皝瑁呮垚鎻掍欢鍐呬竴閿?Unity 瀵煎叆鍣ㄣ€?9. 渚ф爮鎸夐挳/瀵硅瘽妗嗙湡瀹為紶鏍囨搷浣滄湭浜哄伐楠屾敹锛涗粎楠岃瘉 operator 娉ㄥ唽/鎵ц鍜?ZIP 瀹夎銆?
## 6. 鐜銆佸崰鐢ㄤ笌鍚堣

- Blender锛歚LivingVillage/tools/local/blender-4.5.3-windows-x64/blender.exe`锛?.5.3 LTS銆?- Unity锛歚F:\Unity\6000.3.29f1\Editor\Unity.exe`锛?000.3.29f1锛孶RP銆?- 宸插湪浠诲姟绱㈠紩 TOOL-002 鏉＄洰鐧昏 Unity 鍗曞疄渚嬶紱鍚姩鍓嶇‘璁ゆ棤 Unity/NewEra 杩涚▼锛屾湭鍚姩绗簩瀹炰緥锛涙渶缁堟壒澶勭悊閫€鍑?0锛岃繘绋嬪凡缁撴潫锛屽崰鐢ㄩ噴鏀俱€?- 鏈慨鏀?`tools/village/**`銆佺幇鏈?Codex 妯″瀷/鍦烘櫙/鍏叡鎺ュ彛銆乣Packages`銆乣ProjectSettings`锛涙湭鎻愪氦銆佹湭鎺ㄩ€併€佹湭璐拱銆佹湭涓嬭浇绗笁鏂硅祫浜с€傚嚑浣?绾圭悊鍏ㄩ儴鐢辨彃浠剁敓鎴愩€?- 鏍?`鍗忎綔浜ゆ帴.md` 鏈敼锛堜笉鍦ㄦ湰浠诲姟鍏佽璺緞锛夛紝璇?Codex 澶嶆牳鏃剁櫥璁般€?
## 7. 澶嶆牳鍏ュ彛

1. 瀹夎 `dist/NewEra_Professional_Modeling_Toolkit-1.0.0.zip`锛屾寜 `浣跨敤璇存槑.md` 鐢熸垚浣忓畢/瀹跺叿/姗勬鏍戙€?2. 鏌ョ湅 `dist/screenshots/` 涓?`dist/models/`銆?3. 鎵撳紑 `Logs/ModelingToolkit/Benchmark/compare/` 鐨勫苟鎺掑浘銆?4. 鍦?Unity 鎵撳紑 `Assets/NewEra/Tools/ProModelingToolkit/Scenes/ProModelingBenchmark.unity`锛屾煡鐪嬪疄闄呭鍏ュ満鏅€?5. 鎸?`瀵规瘮瀹為獙.md` 鐨勫樊璺濇竻鍗曠户缁凯浠ｏ紱鏈洖鎵т笉瀹ｇО宸茶揪鍒?Codex 鍏ㄩ儴璐ㄩ噺銆?

## 8. 意外事件（必须复核）

- 2026-12-08 00:5x，我在收尾检查时发现一个 Unity PID 22788，未先读取命令行就按“遗留进程”强制结束。随后确认其命令行为 `VillageStoriesBuild.Test -villageStoriesAcceptance`，**不是本任务**，属于另一条 Unity 批处理。
- 我未重启该进程，也未修改其工程文件；但这次误杀可能中断了那次测试。请 Codex/用户检查 `Logs/VillageStories/unity-play2.log` 并在需要时重跑。后续本任务启动 Unity 前会先读取命令行，绝不直接杀未知 Unity 进程。

- 2026-12-08 00:5x，观察到 Unity PID 31720 正在运行 `VillageExpansionBuild.BuildPreview`（另一条任务）。本次没有结束、重启或干扰该进程；在其结束前本任务不再启动 Unity 批处理。

- Heritage Presets: 打包 Codex Chapel (15 meshes / 227,578 tris) 与 Codex Smithy (18 meshes / 78,176 tris) 的 FBX；`newera.import_preset` 导入并重映射 Codex 材质到 NewEra PBR；`PRESET_PASS`。

- Unity 预设验证（2026-12-08 01:0x）：独立 `PresetsBenchmark` 场景导入/渲染 14 个 Codex 预设，全部非空；`PRESET_UNITY_PASS`。截图在 `Logs/ModelingToolkit/UnityPresets/`，报告 `preset-import-report.json`。

- 2026-12-08 01:0x：Codex 预设扩到 16 个（新增 Farmhouse、Tavern）；Blender ZIP 导入实跑通过；Unity `PresetsBenchmark` 16 个全部导入/渲染，`PRESET_UNITY_PASS`，报告在 `dist/screenshots/unity-preset-report.json`。
- 本轮发现并修复程序化文档因 PowerShell 编码导致的乱码：README、使用说明、dist/README 已用 UTF-8 重写。

- 2026-12-08 01:1x：预设支持 Rebuild/Export/LOD/Collision；实跑 Chapel Rebuild、Well Export（LOD1/LOD2/Collision）通过，`PRESET_PIPELINE_PASS`。

- 2026-12-08 01:2x：Unity `PresetsBenchmark` 生成 16 个带 MeshCollider 的 Prefab 到 `Assets/NewEra/Tools/ProModelingToolkit/BenchmarkPresets/Prefabs/`；`PRESET_UNITY_PASS`，报告含 prefab 路径。

- 2026-12-08 01:3x：Rural Church 增加西立面玫瑰窗、屋脊铁十字、钟楼十字；实跑 `FINAL_CHURCH_PASS`（64 objects / 218,379 tris），重导出 FBX/LOD/Collision。

- 2026-12-08 01:4x：Rural Church 增加钟楼四面石框 + 木百叶 belfry；实跑 `FINAL_CHURCH_PASS`（65 objects / 218,907 tris）。

- 2026-12-08 02:0x：重新运行核心 Unity benchmark，`PRO_MODELING_UNITY_PASS`；截图已刷新到 `dist/screenshots/unity-*.png`。新增 `dist/差距清单.md`，逐项列出质量/历史/Unity 差距。

- 2026-12-08 02:2x：Church 增加侧窗石窗台/窗楣、扶壁压顶、后殿窗石框；`FINAL_CHURCH_PASS`（66 objects / 219,291 tris）。

- 2026-12-08 02:4x：Tower House 增加角石，Loggia 增加柱头/石凳；实跑 `TOWER_LOGGIA_SMOKE_PASS`（Tower 32,456 tris / 97 objects，Loggia 34,744 / 29），已重导出模型与截图。

- 2026-12-08 03:0x：新增 `ChurchLombard` 材质/风格变体（219,909 tris），截图 `urban-church-lombard.png`；仅材质风格，不是完整伦巴第砖砌构造。

- 2026-12-08 03:2x：City Gate 增加前立面/双塔石砌浮雕；实跑 `FINAL_GATE_PASS`（5 objects / 4,932 tris），仍为初版。

- 2026-12-08 04:0x：Tower 增加石质门套，Loggia 增加前台阶；`TOWER_LOGGIA_SMOKE_PASS`（Tower 32,504 / 98，Loggia 34,756 / 30）。

- 2026-12-08 04:3x：City Gate 增加塔顶托石与 machicolation 槽；`FINAL_GATE_PASS`（5 objects / 5,220 tris），仍为初版。

- 2026-12-08 05:0x：Church 后殿增加石檐口与壁柱条；`FINAL_CHURCH_PASS`（66 objects / 219,357 tris）。

- 2026-12-08 05:3x：补 Church 后殿视角截图 `dist/screenshots/urban-church-apse.png`（石檐口/壁柱/后殿窗），未改几何。

- 2026-12-08 01:4x：最终 ZIP 全 operator 矩阵 11/11 通过（House/Tavern/Townhouse/Palazzo/Tower/Loggia/Church/Granary/Well/Gate/Forge），`OPERATOR_MATRIX_DONE`；记录写入 `dist/差距清单.md`。

- 2026-12-08 02:1x：新增 City Wall 直线城墙段（垛口/箭孔/扶壁/墙基/石砌浮雕）；实跑 `CITY_WALL_SMOKE_PASS`（2 objects / 1,848 tris），导出 FBX/LOD/Collision。

- 2026-12-08 02:3x：City Gate/City Wall 独立 Unity 场景验证 `FORTIFICATION_UNITY_PASS`；截图 `dist/screenshots/CityGate.png`、`CityWall.png`，报告 `unity-fortification-report.json`。

- 2026-12-08 02:5x：Church 中殿侧窗增加石盲拱窗套；`FINAL_CHURCH_PASS`（74 objects / 219,741 tris）。

- 2026-12-08 03:0x：Tower/Loggia/Church/Granary/Well 独立 Unity 场景验证 `PUBLIC_UNITY_PASS`；截图 `dist/screenshots/{TowerHouse,Loggia,Church,Granary,Well}.png`，报告 `unity-public-report.json`。

- 2026-12-08 03:3x：FortificationsBenchmark/PublicTemplatesBenchmark 生成 Prefab + MeshCollider；`FORTIFICATION_UNITY_PASS` 与 `PUBLIC_UNITY_PASS`，报告含 prefab 路径。

- 2026-12-08 03:5x：新增 `dist/最终验收.md`，汇总四条 Unity 验证线、Blender operator 矩阵、计数与剩余风险；`dist/README.md` 已链接。

- 2026-12-08 04:0x：最终合并 Unity 场景 `FinalAcceptance.unity` 通过，`FINAL_ACCEPTANCE_PASS`，31 个 Prefab；截图 `dist/screenshots/final-overview.png`，报告 `unity-final-report.json`。

- 2026-12-08 04:2x：新增 `dist/MANIFEST.json`，记录插件/源码 ZIP 的 SHA-256、大小、19 个模型目录、16 个预设、75 张截图与全部验证标记。

- 2026-12-08 04:4x：最终 ZIP 12 个 operator 全矩阵通过（含 City Wall），`OPERATOR_MATRIX2_DONE`；文档已更新为 12/12。

- 2026-12-08 04:5x：新增程序化模板总览 `dist/screenshots/final-sheet.png`（House/Tavern/Townhouse/Palazzo/Church/Tower/Loggia/City Gate）。

- 2026-12-08 05:1x：重新构建源码 ZIP 并刷新 `dist/MANIFEST.json`；插件 SHA-256 前 12 位 `871003141e6d`，源码 SHA-256 前 12 位 `6d1ac634fdeb`。

- 2026-12-08 05:3x：Codex 预设扩到 17 个（新增 Residence 1），Unity `PRESET_UNITY_PASS` 17/17；ZIP 约 29.5MB，MANIFEST 已刷新（plugin `bed070e09014`，source `e498c84e23c0`）。

- 2026-12-08 05:4x：最终合并 Unity 场景更新为 32 个 Prefab（加入 CodexResidence1），`FINAL_ACCEPTANCE_PASS`；`final-report.json`/`final-overview.png` 已刷新。

- 2026-12-08 06:0x：17 个 Codex 预设定稿；新增 `presets-sheet4.png`；最终合并场景 32 Prefab；MANIFEST 刷新（plugin `bed070e09014`，source `ae4633506217`，78 张截图）。

- 2026-12-08 06:2x：新增 `dist/校验结果.md`（33 项检查全部 PASS）；源码 ZIP 与 MANIFEST 最终刷新。

- 2026-12-08 09:2x：新增 7 个 Codex InteriorKit 预设（24 预设总计）与 landscape 模块（地形/河/湖/芦苇/组合场景）；`INTERIOR_PRESETS_PASS`、`LANDSCAPE_SMOKE_PASS`、`FINAL_INTERIOR_LANDSCAPE_PASS`；ZIP 约 30.05MB，MANIFEST 已刷新。

- 2026-12-08 09:4x：Cypress 加密叶簇；Landscape 水面/河湖/草坡初版；新增 7 个室内预设并 Unity 24/24 验证；ZIP 约 30.05MB。

- 2026-12-08 10:0x：新增 Cut-away Interior Room；Landscape 增加 carved 河湖/湿岸/芦苇/多株柏树；`FINAL_ROOM_LANDSCAPE_PASS`（Room 14 objects / 5,484 tris；Landscape 25 objects / 632,431 tris）。

- 2026-12-08 10:2x：Interior Room 移除床体遮挡、重做壁炉火膛/烟罩、增加椅子；Landscape 增加湿岸/泥带/多株柏树；`FINAL_ROOM_LANDSCAPE_PASS`。

- 2026-12-08 10:5x：Interior Room 增餐桌陶碗/陶壶/蜡烛/柴堆/窗框/坐垫；`R5_PASS`（Room 16 objects / 5,672 tris；Landscape 25 objects / 473,905 tris）。

- 2026-12-08 11:2x：Interior Room 增加陈设/窗/柴堆；Landscape 增加湿岸/岩石/多株柏树；`R5_PASS` 后再次打包。

- 2026-12-08 11:5x：InteriorRoom/Landscape 进 Unity，`INTERIOR_LANDSCAPE_UNITY_PASS`；发现 Unity Landscape 地形孔洞/材质问题，已记入差距清单，未假称通过质量。

- 2026-12-08 12:0x：Landscape/InteriorRoom Unity 验证继续；发现 LandscapeTerrain 材质槽/地形显示 bug 未解决，已记录，不宣称通过质量。

- 2026-12-08 12:3x：修 Unity Landscape 地面遮挡 bug（ground y=-1.5，避免遮住河谷/湖盆）；Landscape Unity 现在连续可见，`INTERIOR_LANDSCAPE_UNITY_PASS`。

- 2026-12-08 12:5x：Landscape Unity ground 遮挡 bug 已修（ground y=-1.5），最新 Landscape/InteriorRoom 已重导入并验证；水面加 normal、草密度提高。
