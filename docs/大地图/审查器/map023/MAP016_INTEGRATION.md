# Agent 接入 MAP-016
使用完整包在独立目录运行验证，勿覆盖原仓库。若在MAP-015上增量迁移，替换 landscape.js、viewer.js、index.html，新增 water_art/、tools/build_water_art.py、tools/render_water_art.py、tools/test_water_art.cjs，更新 tools/export_landscape_views.cjs；当前预览与文档另行更新。旧水系数据文件保留，运行时以water_art/lakes.json和water_art/water.png为准。
- `water_art/lakes.json` 维持原湖泊ID及结构；6个新ID以gshhg_开头。所有geometrySource/surfaceSource必须保留，现代湖泊参考不得写入正式1450历史档案。
- `water.png` R=湖泊覆盖，G=继承河流遮罩，B=水域距岸距离的归一化代理（非真实水深）；线性纹理。湖面平面与着色网格由`LandscapeLayer.lakeGeometry`生成，近景湖面三角形预算30000。`shoreAdjuster`局部艺术化修岸，不写回DEM。
- 河流连续线带三列材质（两岸与中间水面），共享截面；河面随地形而非水力学水平面。地理、政治、聚落坐标不变。
- 实机验收：在自然与行政模式检查湖泊、河流、海岸可辨认，植被不覆盖水域，LOD接缝无跳高；检查WebGL2着色器编译与纹理大小、1080p/1440p帧率、内存。正式Unity迁移未实施。不要在静态验收之前添加军队、人物、商队和船只。
