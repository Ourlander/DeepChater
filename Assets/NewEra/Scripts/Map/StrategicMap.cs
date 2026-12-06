using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;

namespace NewEra.Strategy
{
    // IMGUI keeps the first atlas independent of optional UI packages and input assets.
    public sealed class StrategicMap : MonoBehaviour
    {
        Atlas atlas;
        Texture2D terrain, white;
        Font font;
        GUIStyle text, title, small, button;
        string current = "loc_florence", selected = "loc_siena", message = "";
        List<Road> route;
        float zoom = 1, progress;
        Vector2 pan, scroll;
        bool sea = true, showRoads = true, playing, dragging;
        int speed = 1;
        double elapsedDays;
        Rect viewport, mapRect;
        string testSavePath;
        readonly Color ink = new Color(.88f, .92f, .88f);
        string SavePath => testSavePath ?? Path.Combine(Application.persistentDataPath, "strategic-map-v1.json");

        [Serializable] public class TravelSave
        {
            public int version = 1;
            public string current, selected;
            public float progress;
            public double elapsedDays;
            public bool sea;
            public string[] roadIds;
        }

        void Awake()
        {
            Application.runInBackground = true;
            atlas = JsonUtility.FromJson<Atlas>(Resources.Load<TextAsset>("StrategicMap/atlas").text);
            atlas.Validate();
            terrain = Resources.Load<Texture2D>("StrategicMap/terrain");
            white = Texture2D.whiteTexture;
            var fonts = Font.GetOSInstalledFontNames();
            var name = fonts.FirstOrDefault(n => n == "Microsoft YaHei") ??
                fonts.FirstOrDefault(n => n == "Noto Sans CJK SC") ?? "Arial";
            font = Font.CreateDynamicFontFromOSFont(name, 16);
            Plan();
        }

        void Update()
        {
            if (!playing || route == null || route.Count == 0) return;
            Advance(Time.deltaTime * speed * .12);
        }

        void Advance(double budget)
        {
            while (budget > 0 && route.Count > 0)
            {
                var edge = route[0];
                var used = Math.Min(budget, (1 - progress) * edge.days);
                progress += (float)(used / edge.days);
                elapsedDays += used;
                budget -= used;
                if (progress < .999999f) break;
                current = edge.from_id == current ? edge.to_id : edge.from_id;
                route.RemoveAt(0);
                progress = 0;
            }
            if (route.Count == 0) { playing = false; message = "已抵达 " + atlas.Nodes[current].name_zh; }
        }

        IEnumerator Start()
        {
            var args = Environment.GetCommandLineArgs();
            int capture = Array.IndexOf(args, "-mapSmoke");
            if (capture < 0 || capture + 1 >= args.Length) yield break;
            testSavePath = Path.Combine(Application.temporaryCachePath, "map-smoke-" + Guid.NewGuid() + ".json");
            selected = "loc_rome";
            Plan();
            Advance(.25);
            var expectedProgress = progress;
            Save();
            if (!File.Exists(SavePath)) throw new IOException("Smoke save failed");
            progress = 0;
            Load();
            if (Math.Abs(progress - expectedProgress) > .00001 || elapsedDays != .25)
                throw new Exception("Travel save roundtrip failed");
            File.WriteAllText(SavePath, "{\"version\":99}");
            Load();
            if (Math.Abs(progress - expectedProgress) > .00001)
                throw new Exception("Invalid save mutated travel");
            Advance(1000);
            if (current != "loc_rome" || progress != 0 || route.Count != 0)
                throw new Exception("Travel arrival failed");
            File.Delete(SavePath);
            testSavePath = null;
            current = "loc_florence"; selected = "loc_siena"; elapsedDays = 0;
            Plan(); message = "";
            yield return new WaitForSeconds(2);
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(args[capture + 1]);
            yield return new WaitForSeconds(2);
            Debug.Log("MAP_RUNTIME_PASS save/load/rejection/arrival/screenshot");
            Application.Quit();
        }

        void Plan()
        {
            route = atlas.Route(current, selected, sea);
            progress = 0;
        }

        void Styles()
        {
            if (text != null) return;
            text = new GUIStyle(GUI.skin.label) { font = font, fontSize = 15, wordWrap = true };
            text.normal.textColor = ink;
            small = new GUIStyle(text) { fontSize = 12 };
            title = new GUIStyle(text) { fontSize = 25, fontStyle = FontStyle.Bold };
            button = new GUIStyle(GUI.skin.button) { font = font, fontSize = 14 };
            button.normal.textColor = ink;
            GUI.skin.font = font;
        }

        void OnGUI()
        {
            if (atlas == null) return;
            Styles();
            var scale = Mathf.Min(Screen.width / 1100f, Screen.height / 720f);
            scale = Mathf.Max(.5f, scale);
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1));
            float w = Screen.width / scale, h = Screen.height / scale;
            Fill(new Rect(0, 0, w, h), new Color(.09f, .13f, .13f));
            GUI.Label(new Rect(24, 15, 220, 38), "新纪元", title);
            GUI.Label(new Rect(180, 25, 400, 25), "欧洲与地中海  /  战略地图", text);
            var calendar = new System.Globalization.JulianCalendar();
            var date = calendar.ToDateTime(1450, 3, 25, 0, 0, 0, 0).AddDays(elapsedDays);
            GUI.Label(new Rect(w - 270, 25, 250, 25),
                $"{calendar.GetYear(date):0000} 年 {calendar.GetMonth(date):00} 月 {calendar.GetDayOfMonth(date):00} 日  {date:HH:mm}", text);
            viewport = new Rect(16, 70, w - 326, h - 115);
            Fill(viewport, new Color(.22f, .37f, .40f));
            float fit = Mathf.Min(viewport.width / 2048, viewport.height / 1280);
            Vector2 size = new Vector2(2048, 1280) * fit * zoom;
            mapRect = new Rect((viewport.width - size.x) / 2 + pan.x,
                (viewport.height - size.y) / 2 + pan.y, size.x, size.y);
            HandleInput();
            size = new Vector2(2048, 1280) * fit * zoom;
            mapRect = new Rect((viewport.width - size.x) / 2 + pan.x,
                (viewport.height - size.y) / 2 + pan.y, size.x, size.y);
            GUI.BeginGroup(viewport);
            GUI.DrawTexture(mapRect, terrain);
            if (showRoads)
                foreach (var edge in atlas.roads)
                    DrawRoad(edge, edge.mode == "sea" ? new Color(.68f, .83f, .85f, .4f) :
                        new Color(.28f, .36f, .26f, .38f), 1);
            if (route != null)
                foreach (var edge in route) DrawRoad(edge, new Color(1, .83f, .40f), 3);
            var occupied = new List<Rect>();
            foreach (var node in atlas.locations.OrderBy(n => n.id != current && n.id != selected))
            {
                var p = Position(node);
                if (!new Rect(0, 0, viewport.width, viewport.height).Contains(p)) continue;
                bool focus = node.id == current || node.id == selected;
                float radius = focus ? 6 : node.type == "capital" ? 4 : 2.5f;
                Fill(new Rect(p.x - radius - 1, p.y - radius - 1, radius * 2 + 2, radius * 2 + 2),
                    new Color(.13f, .22f, .22f));
                Fill(new Rect(p.x - radius, p.y - radius, radius * 2, radius * 2),
                    focus ? new Color(1, .85f, .43f) : PolityColor(node.polity_id));
                if (focus || zoom > 2 || node.type == "capital")
                {
                    var label = new Rect(p.x + 9, p.y - 11, Mathf.Max(72, node.name_zh.Length * 13), 23);
                    if (!focus && occupied.Any(r => r.Overlaps(label))) continue;
                    occupied.Add(label);
                    Fill(label, new Color(.1f, .19f, .19f, .83f));
                    GUI.Label(label, node.name_zh, small);
                }
            }
            var player = Position(atlas.Nodes[current]);
            if (route != null && route.Count > 0)
            {
                var next = route[0].from_id == current ? route[0].to_id : route[0].from_id;
                player = Vector2.Lerp(player, Position(atlas.Nodes[next]), progress);
            }
            Fill(new Rect(player.x - 4, player.y - 16, 8, 12), Color.white);
            GUI.EndGroup();
            Panel(new Rect(w - 295, 70, 280, h - 115));
            GUI.Label(new Rect(20, h - 34, w - 40, 24),
                string.IsNullOrEmpty(message) ? "1450  ·  地点势力配色  ·  道路为战略示意" : message, small);
        }

        Color PolityColor(string id)
        {
            uint hash = 2166136261;
            foreach (char c in id) hash = (hash ^ c) * 16777619;
            return Color.HSVToRGB((hash % 360) / 360f, .37f, .9f);
        }
        Vector2 Position(Location n) => new Vector2(mapRect.x + n.map_norm.x * mapRect.width,
            mapRect.y + n.map_norm.y * mapRect.height);
        void DrawRoad(Road r, Color color, float width)
        {
            var a = Position(atlas.Nodes[r.from_id]);
            var b = Position(atlas.Nodes[r.to_id]);
            if (r.mode != "sea") { Line(a, b, color, width); return; }
            for (float t = 0; t < 1; t += .08f)
                Line(Vector2.Lerp(a, b, t), Vector2.Lerp(a, b, Mathf.Min(1, t + .04f)), color, width);
        }
        void Fill(Rect r, Color c) { var old = GUI.color; GUI.color = c; GUI.DrawTexture(r, white); GUI.color = old; }
        void Line(Vector2 a, Vector2 b, Color color, float width)
        {
            var matrix = GUI.matrix;
            GUIUtility.RotateAroundPivot(Mathf.Atan2(b.y - a.y, b.x - a.x) * Mathf.Rad2Deg, a);
            Fill(new Rect(a.x, a.y - width / 2, Vector2.Distance(a, b), width), color);
            GUI.matrix = matrix;
        }

        void HandleInput()
        {
            var e = Event.current;
            if (e.type == EventType.ScrollWheel && viewport.Contains(e.mousePosition))
            {
                float old = zoom;
                zoom = Mathf.Clamp(zoom * Mathf.Exp(-e.delta.y * .08f), 1, 7);
                var offset = e.mousePosition - viewport.center;
                pan = offset - (offset - pan) * (zoom / old);
                e.Use();
            }
            if (e.type == EventType.MouseDown && e.button == 1 && viewport.Contains(e.mousePosition)) dragging = true;
            if (e.type == EventType.MouseUp) dragging = false;
            if (dragging && e.type == EventType.MouseDrag) { pan += e.delta; e.Use(); }
            float fit = Mathf.Min(viewport.width / 2048, viewport.height / 1280);
            pan.x = Mathf.Clamp(pan.x, -2048 * fit * zoom * .45f, 2048 * fit * zoom * .45f);
            pan.y = Mathf.Clamp(pan.y, -1280 * fit * zoom * .45f, 1280 * fit * zoom * .45f);
            if (e.type == EventType.MouseDown && e.button == 0 && viewport.Contains(e.mousePosition))
            {
                var local = e.mousePosition - viewport.position;
                var node = atlas.locations.OrderBy(n => Vector2.Distance(local, Position(n))).First();
                if (Vector2.Distance(local, Position(node)) < 15)
                {
                    if (progress > 0) message = "途中可暂停；抵达下一地点后可重新规划。";
                    else { selected = node.id; playing = false; Plan(); message = ""; }
                }
                e.Use();
            }
        }

        void Panel(Rect rect)
        {
            GUI.BeginGroup(rect);
            GUI.Label(new Rect(0, 0, 270, 25), "当前位置  /  " + atlas.Nodes[current].name_zh, text);
            GUI.Label(new Rect(0, 42, 270, 40), atlas.Nodes[selected].name_zh, title);
            var node = atlas.Nodes[selected];
            var polity = atlas.polities.FirstOrDefault(p => p.id == node.polity_id);
            GUI.Label(new Rect(0, 84, 270, 56), (polity?.name_zh ?? node.polity_id) + "\n" + node.name_local, text);
            if (polity != null) GUI.Label(new Rect(0, 143, 270, 45), "统治者：" +
                (polity.confidence == "史料" ? polity.ruler : "资料待核"), small);
            bool newSea = GUI.Toggle(new Rect(0, 199, 140, 25), sea, "包含海路");
            if (newSea != sea && progress == 0) { sea = newSea; playing = false; Plan(); }
            showRoads = GUI.Toggle(new Rect(145, 199, 130, 25), showRoads, "显示道路");
            string summary = route == null ? "暂无连通路线" : route.Count == 0 ? "已在目的地" :
                $"{route.Count} 段行程  ·  {route.Sum(r => r.km):0} km\n预计 {route.Sum(r => r.days) - (route.Count > 0 ? progress * route[0].days : 0):0.0} 天";
            GUI.Label(new Rect(0, 239, 270, 52), summary, text);
            GUI.enabled = route != null && route.Count > 0;
            if (GUI.Button(new Rect(0, 298, 270, 36), playing ? "暂停旅行" : "出发", button)) playing = !playing;
            GUI.enabled = true;
            for (int i = 0; i < 3; i++)
            {
                int value = new[] { 1, 5, 20 }[i];
                if (GUI.Toggle(new Rect(i * 90, 345, 85, 26), speed == value, value + "x", button)) speed = value;
            }
            if (GUI.Button(new Rect(0, 386, 130, 30), "保存", button)) Save();
            if (GUI.Button(new Rect(140, 386, 130, 30), "读取", button)) Load();
            if (GUI.Button(new Rect(0, 428, 130, 30), "全图", button)) { zoom = 1; pan = Vector2.zero; }
            if (GUI.Button(new Rect(140, 428, 130, 30), "托斯卡纳", button))
            {
                zoom = 4;
                float fit = Mathf.Min(viewport.width / 2048, viewport.height / 1280);
                var f = atlas.Nodes["loc_florence"].map_norm;
                pan = new Vector2((.5f - f.x) * 2048 * fit * zoom, (.5f - f.y) * 1280 * fit * zoom);
            }
            if (route != null && route.Count > 0 && rect.height > 540)
            {
                GUI.Label(new Rect(0, 479, 270, 25), "行程", text);
                scroll = GUI.BeginScrollView(new Rect(0, 510, 275, rect.height - 515), scroll,
                    new Rect(0, 0, 245, route.Count * 28));
                var at = current;
                for (int i = 0; i < route.Count; i++)
                {
                    var r = route[i];
                    at = r.from_id == at ? r.to_id : r.from_id;
                    GUI.Label(new Rect(0, i * 28, 245, 26),
                        atlas.Nodes[at].name_zh + (r.mode == "sea" ? "  /  海路" : "  /  陆路"), small);
                }
                GUI.EndScrollView();
            }
            GUI.EndGroup();
        }

        void Save()
        {
            try
            {
                var data = new TravelSave { current = current, selected = selected, progress = progress,
                    elapsedDays = elapsedDays, sea = sea, roadIds = route?.Select(r => r.id).ToArray() };
                var temp = SavePath + ".tmp";
                File.WriteAllText(temp, JsonUtility.ToJson(data, true));
                if (File.Exists(SavePath)) File.Replace(temp, SavePath, SavePath + ".bak");
                else File.Move(temp, SavePath);
                message = "旅行进度已保存";
            }
            catch (Exception ex) { message = "保存失败：" + ex.Message; }
        }
        void Load()
        {
            try
            {
                var data = JsonUtility.FromJson<TravelSave>(File.ReadAllText(SavePath));
                if (data.version != 1 || !atlas.Nodes.ContainsKey(data.current) ||
                    !atlas.Nodes.ContainsKey(data.selected) || !float.IsFinite(data.progress) ||
                    data.progress < 0 || data.progress >= 1 || !double.IsFinite(data.elapsedDays) ||
                    data.elapsedDays < 0 || data.elapsedDays > 100000)
                    throw new InvalidDataException("无效的旅行存档");
                var loaded = data.roadIds == null ? null :
                    data.roadIds.Select(id => atlas.roads.Single(r => r.id == id)).ToList();
                var at = data.current;
                if (loaded != null)
                    foreach (var r in loaded)
                    {
                        if ((!data.sea && r.mode == "sea") || (r.from_id != at && r.to_id != at))
                            throw new InvalidDataException("行程不连通");
                        at = r.from_id == at ? r.to_id : r.from_id;
                    }
                if ((loaded != null && at != data.selected) ||
                    (data.progress > 0 && (loaded == null || loaded.Count == 0)))
                    throw new InvalidDataException("行程终点无效");
                current = data.current; selected = data.selected; progress = data.progress;
                elapsedDays = data.elapsedDays; sea = data.sea; route = loaded; playing = false;
                message = "旅行进度已恢复";
            }
            catch (Exception ex) { message = "读取失败，当前状态保持不变：" + ex.Message; }
        }
    }
}
