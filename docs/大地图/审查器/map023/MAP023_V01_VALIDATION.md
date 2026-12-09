# MAP-023 Fusion 验证记录
- 5个变更 JS 文件 Node 语法检查通过。
- `test_strategic.cjs`：432组视口、缩放、模式组合；25,485个接受标签；碰撞、比例尺、确定性和无效输入测试通过。
- `test_detail.cjs`：8,240组数值检查、Three r149 接口通过。
- `test_political.cjs`：648组解码、元数据、材质注入检查通过（非GPU编译）。
- `test_boundary_detail.cjs`：288组选择、过期请求、像素查询及预期失败回退通过。
- `test_relief.cjs`：模拟纹理加载、释放、故障回退及开关检查通过。
- `test_farm.cjs`：10,201组优先权检查，196个田块图案通过。
- `test_site_integration.cjs`：78个模型轮廓、40组安全选址、7组桥梁逻辑通过。
- 原数据和模型目录 SHA256 与 MAP-022 一致。5张新版 CPU 图使用 MAP-022 的实际网格导出，应用融合版显示规则；不等同于GPU实机效果。未新增真实地形或历史疆界。未验证 WebGL2 GPU 着色器编译、实际帧率或 Unity。
