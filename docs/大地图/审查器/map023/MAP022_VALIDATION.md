# MAP-022 验证记录
- `node tools/test_strategic.cjs`：432组视口、缩放、地图模式组合，24,743个接受标签，保留区/标签/锚点碰撞检查、输入顺序无关、比例尺、无效输入通过。
- `node tools/test_detail.cjs`：8240组数值检查；Three r149 接口通过。
- `node tools/test_political.cjs`：648组ID解码、元数据、材质注入通过（非GPU编译）。
- `node tools/test_boundary_detail.cjs`：288组局部区划选择、异步过期请求及回退通过。
- `node tools/test_relief.cjs`：全局/局部坡面纹理模拟加载、异步释放和故障回退通过。
- MAP-021 的 data、near、relief、surface、landscape、politics、settlements、water_art 目录内317个继承文件 SHA256 完全相同。
- 欧洲实际地形重新导出；托斯卡纳及佛罗伦萨使用同版本 MAP-021 网格导出（本轮没有更改几何）。CPU渲染使用原有网格、材质和投影阴影；共享JS排版，Pillow字体度量近似浏览器。未验证 GPU 着色器实际编译或帧率、Unity实机。未新增 DEM 或历史疆界；仍有旧数据裁切和归属缺失。
