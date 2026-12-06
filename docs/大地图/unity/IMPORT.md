# Unity 数据类与导入说明

## 1. 数据结构（`MapData.cs`）

字段名与 JSON **完全一致**（snake_case），这样 `JsonUtility` 与 Newtonsoft 都能直接用。

```csharp
using System;
using System.Collections.Generic;
using UnityEngine;

[Serializable]
public class MapLocation
{
    public string id;
    public string name_zh;
    public string name_local;
    public float lon;
    public float lat;
    public string type;        // capital / city / port / town
    public string polity_id;
    public string region_id;
    public string tier;        // A / B / C
    public MapNorm map_norm;
    public string confidence;
}

[Serializable]
public class MapNorm
{
    public float x;  // 0..1，左上原点
    public float y;
}

[Serializable]
public class MapRoad
{
    public string id;
    public string from_id;
    public string to_id;
    public string mode;        // land / sea
    public float km;
    public int days;
    public string terrain;
    public int danger;
    public bool seasonal;
}

[Serializable]
public class MapPolity
{
    public string id;
    public string name_zh;
    public string name_local;
    public string capital_id;
    public string type;
    public string ruler;
    public string confidence;
    public string notes;
}

[Serializable]
public class MapRegion
{
    public string id;
    public string name_zh;
    public string parent_id;
}

[Serializable]
public class MapMeta
{
    public int schema_version;
    public MapEra era;
    public MapBounds bounds;
    public MapTexture texture;
    public int node_count;
    public int road_count;
    public int polity_count;
    public List<string> caveats;
}

[Serializable]
public class MapEra
{
    public int start_year;
    public string label;
}

[Serializable]
public class MapBounds
{
    public float west;
    public float east;
    public float south;
    public float north;
}

[Serializable]
public class MapTexture
{
    public int width;
    public int height;
}
```

## 2. 导入步骤

1. 把 `art/europe_1450_routes.png` 拖进 `Assets/Art/Map/`，Texture Type 设为 **Sprite (2D and UI)**，Max Size 设为 **4096**，Compression 选 **None** 或高质量（避免地名糊）。
2. 把 `data/*.json` 放进 `Assets/Data/Map/`，后缀改为 `.txt`（Unity 默认不把 `.json` 当 TextAsset 导入时更省事，或者直接用 `.json` 并把它们标记为 TextAsset）。
3. 把 `MapData.cs` 放进 `Assets/Scripts/Core/`。
4. 反序列化：
   - 用 Newtonsoft（Package Manager 装 `com.unity.nuget.newtonsoft-json`）：
     ```csharp
     var locs = JsonConvert.DeserializeObject<List<MapLocation>>(text);
     ```
   - 用 `JsonUtility` 时必须包一层，因为它不支持顶层数组：
     ```csharp
     [Serializable] class LocationList { public List<MapLocation> items; }
     ```
     并且 JSON 需要是 `{ "items": [...] }` 形式。**推荐 Newtonsoft**，不要为迁就 JsonUtility 改数据格式。

## 3. 用 `map_norm` 放标记

```csharp
Vector2 ToAnchoredPos(MapNorm n, RectTransform mapRect)
{
    return new Vector2(n.x * mapRect.rect.width, -n.y * mapRect.rect.height);
}
```

注意 `map_norm.y` 以**左上**为原点，UI 的 y 轴向上，所以要取负。

## 4. 底图与视图对应

- 底图是 4096×2560，等比缩放即可，**不要**裁切或拉伸，否则标记会偏移。
- 如果要做缩放/平移，把底图与标记放在同一个 `RectTransform` 容器里一起变换，不要分别算。
- 详细经纬度换算需要 LCC 参数时，读 `map_meta.json` 的 `crs`。但目前 `map_norm` 已经算好，直接用即可。

## 5. 建议的运行时结构

```
MapView (Canvas)
├── MapImage        (Image, 底图)
├── RouteLayer      (自绘 Graphic 或 LineRenderer 转 UI)
├── NodeLayer       (每个地点一个 Button 预制体)
└── LabelLayer      (TMP 文本，按 tier 显隐)
```

- 节点预制体按 `tier` 决定显隐：`A` 始终显示，`B` 缩放后显示，`C` 只在地图放大到一定比例后显示。
- 道路用 `RouteLayer` 一次性绘制，不要给每条路建一个对象（185 条会拖慢 UI）。

## 6. 不要做的事

- 不要把 `days`、`danger` 当史料数据写进设定集——它们是玩法参数。
- 不要根据 `polities.json` 的首都位置去推断边界并画色块；数据里没有边界，画出来就是编的。
- 不要直接把 4096 图用于 UI 的逐帧缩放，先按需生成 mip 或用 RawImage + 简化标记层。
