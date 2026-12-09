# MAP-022 接入规范
直接用本包作为 MAP-021 的后继独立审查器。原地理、地形、模型、道路、水系、政治ID与点击查询协议不变。不要把艺术化显示坐标或地表颜色写回地理数据库。保留 MAP-021 的聚落避水、静态桥梁和高度查询。

`strategic.js` UMD exports: `style(kind,area,span,w,mode)` 返回字号、权重、字间距、优先级及城市标记需求或 null；`layout(items,w,h)` 输入 id/x/y/width/height/rank/marker，输出 id、文字中心、真实标记锚点及包围盒。布局只用像素坐标，先高优先级后稳定ID；文字不得覆盖比例尺保留区。`scale(span,w)` 返回地图km和屏幕像素；`geography` 是十个概略自然地名锚点。`tint` 为独立测试用的政治填色参数函数，与 politics.js 中的数值一致。Unity 对应实现应使用实际字体测量、屏幕空间矩形碰撞及原地理坐标投影，不能以标签位置代替聚落位置。

`detail.js` 增加单一 float uniform `dcStrategicFar`，随 span 300–1800 smoothstep；高程、坡度生成高山浅色调；没有新增纹理采样器。`politics.js` 修改填色与边线强度，不改变 ID 纹理读取。`viewer.js` 统一标签排版、比例尺和网格北箭头。`index.html` 新增界面样式与脚本。`tools/render_strategic.py` 重用实际三维网格导出及 CPU 光影、材质，调用 `tools/layout_labels.cjs` 共享排版。CPU 中非城镇标签的高度从大陆粗模近似取得，非浏览器实时截图。

验收时分别检查 7100、1800、450、120、35 地图km视野、4种模式、旋转、不同窗口宽度、字体回退、WebGL2 实机与 Unity。未通过实机验证前保持审查器原型标记，不进行动态系统开发。
