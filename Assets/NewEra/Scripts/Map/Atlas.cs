using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace NewEra.Strategy
{
    [Serializable] public class MapPoint { public float x, y; }
    [Serializable] public class Location
    {
        public string id, name_zh, name_local, type, polity_id, region_id, tier, confidence;
        public float lon, lat;
        public MapPoint map_norm;
    }
    [Serializable] public class Road
    {
        public string id, from_id, to_id, mode, terrain;
        public float km;
        public int days, danger;
    }
    [Serializable] public class Polity { public string id, name_zh, ruler, confidence; }
    [Serializable] public class Era { public int start_year; }
    [Serializable] public class Metadata { public Era era; }
    [Serializable] public class Atlas
    {
        public Location[] locations;
        public Road[] roads;
        public Polity[] polities;
        public Metadata meta;
        public Dictionary<string, Location> Nodes { get; private set; }

        public void Validate()
        {
            if (meta?.era == null || meta.era.start_year != 1450)
                throw new InvalidOperationException("Atlas must use the approved 1450 epoch.");
            Nodes = locations.ToDictionary(n => n.id);
            if (Nodes.Count == 0) throw new InvalidOperationException("Empty atlas.");
            foreach (var n in locations)
                if (n.map_norm == null || !float.IsFinite(n.map_norm.x) ||
                    !float.IsFinite(n.map_norm.y) || n.map_norm.x < 0 || n.map_norm.x > 1 ||
                    n.map_norm.y < 0 || n.map_norm.y > 1)
                    throw new InvalidOperationException("Invalid coordinates: " + n.id);
            foreach (var r in roads)
                if (!Nodes.ContainsKey(r.from_id) || !Nodes.ContainsKey(r.to_id) ||
                    r.days <= 0 || r.km <= 0)
                    throw new InvalidOperationException("Invalid road: " + r.id);
        }

        public List<Road> Route(string from, string to, bool allowSea)
        {
            if (!Nodes.ContainsKey(from) || !Nodes.ContainsKey(to)) return null;
            var distance = Nodes.Keys.ToDictionary(k => k, _ => float.PositiveInfinity);
            var previous = new Dictionary<string, Road>();
            var remaining = new HashSet<string>(Nodes.Keys);
            distance[from] = 0;
            while (remaining.Count > 0)
            {
                var current = remaining.OrderBy(k => distance[k]).First();
                if (float.IsPositiveInfinity(distance[current])) break;
                remaining.Remove(current);
                if (current == to) break;
                foreach (var edge in roads)
                {
                    if (!allowSea && edge.mode == "sea") continue;
                    var next = edge.from_id == current ? edge.to_id :
                        edge.to_id == current ? edge.from_id : null;
                    if (next == null || !remaining.Contains(next)) continue;
                    var candidate = distance[current] + edge.days;
                    if (candidate >= distance[next]) continue;
                    distance[next] = candidate;
                    previous[next] = edge;
                }
            }
            if (from == to) return new List<Road>();
            if (!previous.ContainsKey(to)) return null;
            var path = new List<Road>();
            for (var node = to; node != from;)
            {
                var edge = previous[node];
                path.Add(edge);
                node = edge.from_id == node ? edge.to_id : edge.from_id;
            }
            path.Reverse();
            return path;
        }
    }
}
