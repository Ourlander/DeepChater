# MAP-017 接入及验收
完整包替换独立审查目录，不覆盖正式 Unity 工程。新增 static_light.js，修改 viewer.js、index.html、settlements.js、landscape.js、tools/export_landscape_views.cjs。其余地理、聚落与水系资产不变。

阴影由 `StaticMapLight.create(THREE,renderer,scene)` 创建；每帧在地形及静态模型更新之后、主摄像机 render 前调用 update(cx,cy,cz,span,aspect,on)。它使用单独光源相机与深度纹理，world-space 遮挡，非烘焙AO。固定光线方向 (-.46,.77,-.43) 与地形光照一致，建筑太阳方向同步。MeshBasic/Standard 通过已有 onBeforeCompile 链追加遮挡，须保持 ShaderChunk 锚点。当前仅支持本包非实例化静态网格；后续若引入 InstancedMesh，须扩展世界坐标与缓存计算。水面/路带 dcNoCast=true。深度 pass 临时 scene.overrideMaterial，try/finally 恢复原目标与材质。Unity 需另行实现对应 URP/HDRP shadow caster / receiver，不可直接把浏览器 JS 当 C# 接入。

实机验收：同一佛罗伦萨视角切换阴影；检查树下、建筑边缘和山谷，观察阴影条纹、漏光和闪烁。切换行政图检查边界、河湖可见性。缩放到320地图公里以上确认停止附加深度 pass。切换分块、连续移动以及 WebGL 上下文丢失恢复。记录 GPU、分辨率、显存、帧率和控制台着色器错误。若无法稳定运行，关闭阴影；保持静态地图优先。未进行这些实机测试。
