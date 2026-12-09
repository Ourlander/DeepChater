# MAP-019 Agent 接入说明
以完整目录运行，不混用旧 JS 与新纹理。主要变更 landscape.js、landscape/fields.png、landscape/meta.json、viewer.js、index.html；继承的投影、LOD、政区编号、聚落位置及水系均不改。字段 `landscape/farm_art.json` 只用于美术元数据，不要导入经济/地籍系统。`farmPriority(forest,farm)` = smoothstep(.06,.30,farm-.65*forest)，CPU树木候选以独立哈希和该权重排除；shader 使用同一函数形态，采用连续纹理采样，CPU用原始覆盖格点，因此边缘不能保证逐像素一致。使用14地图公里平铺，纹理仍会重复；底色南北色调为艺术化。Unity后续应移植同一UV和混合公式，并根据贴图导入设置使用 sRGB、Repeat、mipmaps、各向异性过滤；不增加阴影采样器。实际GPU、Unity运行未验证。

验收：35地图公里和120地图公里视野下田野和森林能分辨、河湖不被田块覆盖、自然和行政模式都保留山丘起伏。远景不要依赖细小田埂。不得把艺术图案当作1450年实际耕地。使用同一相机比较，并检查低端GPU采样器和内存预算。动态开发保持暂停。
