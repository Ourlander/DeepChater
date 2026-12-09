# MAP-023 RC1 工程验证与已知问题
- `test_art_profile.cjs`：90,972个连续权重样本（20–7600地图km、12参数），4个锚点端值、11个固定相机、色板不修改源记录、冻结配置、材质淡出注入模拟通过。注意：端值与连续数学测试不是实际画面连续性验收。
- `test_strategic.cjs`：432组合、25,485标签，避碰等通过；`test_detail.cjs`：8,240数值检查通过。
- `test_political.cjs`：648组ID解码与材质注入；`test_boundary_detail.cjs`：288组选择、故障与过期回退；`test_relief.cjs`：模拟资源加载与回退；均通过。
- `test_farm.cjs`：10,201组优先权、196图案；`test_site_integration.cjs`：78轮廓、40选址、7桥梁；`test_forest.cjs`：360变体、11,360非退化三角形、1,700避水测试；`test_settlements.cjs`：78资产、252记录、2,016调度；`test_water_art.cjs`：91湖面；`test_static_light.cjs`：2,336组数值、缓存回退；均通过。
- `art_asset_preservation.json`：与 MAP-022 完整包中322个原数据/资产文件逐字节 SHA256 一致。未改地理坐标和ID，也未提高真实高程精度。
- 实际网格导出欧洲、托斯卡纳、佛罗伦萨，产生五张新版CPU诊断图以及欧洲同镜头留档对比，分辨率1440×864（外加图注）；不等同于浏览器实时画面。CPU字体度量及材质采样为近似，未复现实例片元淡出、标签透明度的全部效果。
- 两次 Chromium WebGL2 context probe（默认、软件）均失败；真实shader编译、实机截图、GPU帧率、显存、调用数、加载时间均未验收。详见 `PERFORMANCE_REPORT.md` 与 `visual_review/*.json`。11镜头仅有配置，未生成全套真实截图。自动采集工具本身的真实GPU路径也未验证。
- 当前地图仍有旧数据裁切、真实DEM/历史归属不足、近景比例及港口衔接不足；四级权重连续不代表原有几何LOD、湖面网格、文字碰撞完全无突变。游戏预览界面未在实际GPU设备视觉验收。候选版未正式冻结。
