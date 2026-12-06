// 《新纪元》大地图数据结构
//
// 字段名与 docs/大地图/data/*.json 完全一致（snake_case）。
// 用 Newtonsoft 反序列化最直接；用 JsonUtility 时需要外层包一个类，
// 因为 JsonUtility 不支持顶层数组。
//
// 生成来源：tools/map/build_europe_map.py
// 不要手改这个文件里的字段名，除非同时改 JSON 与生成脚本。

using System;
using System.Collections.Generic;

namespace NewEra.Map
{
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
        public string tier;        // A 首版细节区 / B 战略节点 / C 背景节点
        public MapNorm map_norm;
        public string confidence;
    }

    [Serializable]
    public class MapNorm
    {
        public float x;  // 0..1，左上为原点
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
        public string terrain;     // plains / hills / forest / mountains / coast / sea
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
        public string confidence;  // 史料 / 待核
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
}
