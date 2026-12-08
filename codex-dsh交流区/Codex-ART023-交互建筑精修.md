# ART-023 重点交互建筑精修

负责人Codex，2026-12-07。用户新决定：不要求所有建筑同等精细，教堂/铁匠铺等高交互或任务建筑优先投入。不是复制《刺客信条》资产，也不宣称已达到其画面质量。

## 修改

- `docs/美术资产/建筑分级标准.md`：重点交互、普通可达、背景三档，明确精修范围和质量验收分离。
- `docs/美术资产/资产登记.json`：现有四种候选增加建筑分级，教堂最新证据指向本报告，仍待验收。
- `tools/village/church_masonry.py`：新建教堂专用径向石块/门窗框建模模块。
- `tools/village/build_church_template.py`：后殿由平面分缝改为有厚度的错缝石块，连续内核封闭砂浆缝；石块内外曲面随圆周细分，表面微差；门柱拆块，侧窗增加真实石框、窗台和过梁。未封堵窗洞。
- `tools/village/source/ChurchTemplate/`：重生成Blender/FBX/清单；仍15个网格，回读227578三角面，主屋顶LOD63228/45340未改。此前主模型215702面，新增11876面，增加来自实际结构而非贴图。
- `Assets/NewEra/Editor/ChurchTemplateBuild.cs`：新增后殿眼高及侧窗近景；为StoneTone创建5种共享贴图、可实例化的教堂本地石色材质，不修改谷仓材质。
- `Assets/NewEra/BuildingTemplates/Church/`：重导模型与总装、部件、场景、5种石色材质及对应meta。坐标、稳定ID、门交互、施工阶段不改。
- 根交接及任务索引仅更新本轮段落。

## 验证

Blender实际执行 `--background --python-exit-code 1 --python tools/village/build_church_template.py`，`Logs/art023-blender.log` 包含 `CHURCH_MODEL_PASS`；15网格、UV、三角化、有限坐标回读通过，错误日志为空。不是Unity运行验收替代品。

Unity导入入口 `ChurchTemplateBuild.Run`；Play入口 `ChurchTemplatePlayCheck.Run -churchAcceptance`。最终结果见下文追加。

实际Unity导入日志 `Logs/art023-unity.log`：LOD63228/45340，`CHURCH_PHYSICS_PASS`、`CHURCH_TEMPLATE_PASS meshes=15 triangles=227578`，退出码0。已查看 `Logs/ChurchReview/portal.png`、`window-close.png`、`apse-stone-close.png`：入口及窗框结构有效，但后殿暗、石面平和中殿分面感仍明显，不能批准美术。

实际Play日志 `Logs/art023-play.log`：关门阻挡、共享交互开门、到后殿、返回全部通过，`CHURCH_PLAY_PASS ... travelled=24.04383`；进程自行退出。资产JSON解析4条及分级核对通过，已跟踪协作文本 `git diff --check` 通过，仅有LF/CRLF提示。Unity与编辑范围已释放。

## 未完成与边界

仍非正式美术批准。立面石块仍偏规整，石面纹理偏平、室内暗、主屋瓦重复和远景棱面仍在；后殿无专门LOD，新增石块增加面数与材质批次，未经Player性能测量。没有用面数增长证明质量达标。

本轮无新增家具、祭坛、任务、铁匠玩法、背景建筑或人物动画；保留原有门交互。下一步优先现场可操作点/室内照明，但不在原型未通过前批量铺全村。历史构造尺寸仍为本地DSH资料约束下的设计推测，未完成专家历史审查。本轮线上查询没有取得可用证据，不声称完成新的在线研究。

Unity独立LOD文件名命名警告沿用；显式LODGroup有效，不称零警告。未跑全村回归、独立Player构建或专项性能验收。

无购买、Git提交、推送；未改DSH地图、冻结工程、其他模板及公共控制器。
