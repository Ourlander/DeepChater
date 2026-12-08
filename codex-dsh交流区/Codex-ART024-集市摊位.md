# ART-024 集市摊位结构候选

Codex，2026-12-07。按用户澄清修正：教堂、铁匠铺只是例子；建筑精细度由具体场景实例的交互/任务/停留程度决定，不绑定类型。已修改 `docs/美术资产/建筑分级标准.md` 和资产登记，所有模板的实例等级改为待定，不再限定开发方向。

## 实际交付

按 `建模资产.txt` P0 ARC-TS-042 制作独立木制集市摊位，不是新增住宅换色。8个结构网格：斜撑木架、独立支架柜台、前挡板、木销、垂坠布篷、下垂布边、四角绑绳、空展示盘。尺寸约3.3×2.1×2.6米，为设计推测，不是历史实测复原。布篷为固定曲面厚网格，无实时布料模拟。

- `tools/village/build_market_template.py`：原创Blender生成脚本，只读复用现有网格/木材工具与教堂材质设置。
- `tools/village/source/MarketTemplate/`：blend、FBX、木材图、manifest。
- `Assets/NewEra/BuildingTemplates/Market/`：模型、总装Prefab、8部件、三阶段配置、检查场景、说明、运行通行脚本及meta。
- `Assets/NewEra/Editor/MarketTemplateBuild.cs`、`MarketTemplatePlayCheck.cs`及meta：导入/物理/截图/Play入口。
- 资产登记新增第5条候选、分级标准、任务索引和根交接对应段。

材质只读复用现有ArtStudy木材/亚麻材质和既有许可来源；未下载或提取商业游戏资产。本轮主要参考用户本地资产清单与DSH `05-聚落形态与建筑.md` 的广场/集市要求；具体篷架形式待历史审查。

## 实测

Blender `--background --python-exit-code 1 --python tools/village/build_market_template.py`；`Logs/art024-blender.log` 有 `MARKET_MODEL_PASS`，8网格14712三角面，回读三角化/有限坐标通过。绳索暂无纹理UV，其他网格有UV，未将局部缺失写成全资产UV通过。

Unity `-batchmode -quit -executeMethod MarketTemplateBuild.Run`：首轮编译发现 `NewEra.Time` 命名空间遮蔽，已用 `UnityEngine.Time` 修复，保留失败日志 `Logs/art024-unity.log`。最终 `Logs/art024-unity-final.log` 退出0，`MARKET_TEMPLATE_PASS meshes=8 triangles=14702`，三阶段显示、客户/商贩/侧边胶囊净空和柜台碰撞检查通过。Unity导入面数略有优化，不虚报与Blender相同。

Unity `-batchmode -executeMethod MarketTemplatePlayCheck.Run -marketAcceptance`：实际复用VillagePlayer绕左右侧、进入后方商贩位再返回客户侧，`Logs/art024-play.log` / `Logs/MarketReview/play-result.txt` 记录 `MARKET_PLAY_PASS ... travelled=11.594`，进程自行退出。是控制器自动路线，不是手动试玩或NavMesh AI。

已查看 `Logs/MarketReview/front.png`、`vendor.png`、`play-return.png`；画面非空，木架/柜台/布篷显示正常，玩家路线无阻挡。木材重复、布面偏亮偏平、绑绳不够明显，仍待美术返工，未批准成品质量。

资产登记JSON实际解析5条。原有村庄/地图/建筑/人物公共代码未改。

## 未完成

没有货物、交易UI/经济、商贩NPC、任务、背景建筑包、LOD、烘焙光照、专项性能或独立Player构建；没有全村接入/全村玩法回归。未改变暂停人物动作和先建筑后内饰的要求。

总装稳定ID `toscana_market_01`，客户与商贩锚点只是预留位置，不冒充交互实现。素材/几何增加不等于专业建模品质。`artApproved=false`，历史与美术均待审。

无购买/提交/推送；Unity与编辑范围已释放。
