using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using NewEra.Time;
using UnityEngine;

namespace NewEra.Village
{
    public sealed class VillageSession : MonoBehaviour
    {
        public VillagePlayer player;
        public Camera cameraView;
        public Transform body;
        public Material woodMaterial, clothMaterial;
        readonly VillageState state = new VillageState();
        readonly GameClock clock = new GameClock();
        public int MinuteOfDay => (int)((480 + state.Data.minutes) % 1440);
        VillageItem[] items;
        HashSet<string> validIds;
        readonly List<GameObject> shelters = new List<GameObject>();
        VillageItem focused;
        bool bag, placing;
        string notice = "";
        float noticeUntil;
        Vector3 placement;
        bool canPlace;
        float sessionMinute;
        GameObject ghost;
        string testPath;
        GUIStyle label, heading;
        string SavePath => testPath ?? Path.Combine(Application.persistentDataPath, "tuscan-village-v1.json");

        void Awake()
        {
            Application.runInBackground = true;
            player.Initialize(cameraView, body);
            items = FindObjectsByType<VillageItem>(FindObjectsSortMode.None);
            validIds = new HashSet<string>(items.Select(i => i.id));
        }
        void Update()
        {
            if (player.Testing) return;
            if (Input.GetKeyDown(KeyCode.Tab))
            {
                bag = !bag; player.MenuOpen = bag;
            }
            if (Input.GetKeyDown(KeyCode.F5)) Save();
            if (Input.GetKeyDown(KeyCode.F9)) Load();
            focused = items.Where(i => i.gameObject.activeSelf &&
                Vector3.Distance(i.transform.position, player.transform.position + Vector3.up * .6f) < 2.3f)
                .OrderBy(i => Vector3.Distance(i.transform.position, player.transform.position)).FirstOrDefault();
            if (!player.MenuOpen && !placing && Input.GetKeyDown(KeyCode.E) && focused) Collect(focused);
            if (!player.MenuOpen && Input.GetKeyDown(KeyCode.R)) Rest();
            if (!player.MenuOpen && Input.GetKeyDown(KeyCode.B))
            {
                placing = !placing;
                if (!placing && ghost) Destroy(ghost);
            }
            if (placing) Placement();
            if (!player.MenuOpen)
            {
                sessionMinute += UnityEngine.Time.deltaTime / 5;
                if (sessionMinute >= 1)
                {
                    state.Data.minutes += (long)sessionMinute;
                    sessionMinute -= Mathf.Floor(sessionMinute);
                }
            }
            state.Data.energy = Mathf.Max(0, state.Data.energy - UnityEngine.Time.deltaTime * .015f);
        }
        bool Collect(VillageItem item)
        {
            if (Vector3.Distance(item.transform.position, player.transform.position + Vector3.up * .6f) > 2.3f ||
                !item.gameObject.activeSelf) return false;
            if (!state.Collect(item.id, item.food)) return false;
            item.gameObject.SetActive(false);
            Notify(item.food ? "拾取了落果" : "拾取了枯枝");
            return true;
        }
        void Rest()
        {
            if (!player.GetComponent<CharacterController>().isGrounded)
            {
                Notify("站稳后再休息"); return;
            }
            state.Rest(); Notify("休息了半小时");
        }
        void Placement()
        {
            var forward = Quaternion.Euler(0, player.Yaw, 0) * Vector3.forward;
            var origin = player.transform.position + forward * 3.2f + Vector3.up * 4;
            canPlace = Physics.Raycast(origin, Vector3.down, out var hit, 9, ~(1 << 2));
            placement = hit.point;
            canPlace &= hit.normal.y > .88f && Mathf.Abs(placement.x) < 115 && Mathf.Abs(placement.z) < 115;
            if (canPlace)
                canPlace = !Physics.CheckBox(placement + Vector3.up * .75f, new Vector3(1.1f, .65f, 1),
                    Quaternion.Euler(0, player.Yaw, 0), ~(1 << 2), QueryTriggerInteraction.Ignore);
            if (!ghost)
            {
                ghost = GameObject.CreatePrimitive(PrimitiveType.Cube); ghost.name = "Placement preview";
                Destroy(ghost.GetComponent<Collider>()); ghost.layer = 2;
                ghost.transform.localScale = new Vector3(2.1f, .08f, 1.9f);
            }
            ghost.transform.SetPositionAndRotation(placement + Vector3.up * .1f, Quaternion.Euler(0, player.Yaw, 0));
            ghost.GetComponent<Renderer>().material.color = canPlace && state.Data.wood >= 3
                ? new Color(.23f, .65f, .43f) : new Color(.7f, .25f, .2f);
            if (!player.MenuOpen && Input.GetMouseButtonDown(0))
            {
                if (!canPlace) { Notify("这里的坡度或空间不合适"); return; }
                if (state.Data.wood < 3) { Notify("需要三份枯枝"); return; }
                PlaceShelter();
            }
        }
        bool PlaceShelter()
        {
            if (!canPlace || state.Data.wood < 3 || state.Data.shelters.Count >= 64) return false;
            var data = new PlacedShelter { id = Guid.NewGuid().ToString("N"), position = placement, yaw = player.Yaw };
            state.Data.wood -= 3; state.Data.shelters.Add(data); shelters.Add(MakeShelter(data));
            Notify("搭好了小型遮棚"); return true;
        }
        GameObject MakeShelter(PlacedShelter data)
        {
            var root = new GameObject("Shelter " + data.id);
            root.transform.SetPositionAndRotation(data.position, Quaternion.Euler(0, data.yaw, 0));
            for (int i = 0; i < 4; i++)
            {
                var post = GameObject.CreatePrimitive(PrimitiveType.Cube);
                post.transform.SetParent(root.transform, false);
                post.transform.localPosition = new Vector3(i % 2 == 0 ? -1 : 1, .85f, i < 2 ? -.8f : .8f);
                post.transform.localScale = new Vector3(.09f, 1.7f, .09f);
                post.GetComponent<Renderer>().sharedMaterial = woodMaterial;
            }
            var roof = GameObject.CreatePrimitive(PrimitiveType.Cube);
            roof.transform.SetParent(root.transform, false);
            roof.transform.localPosition = Vector3.up * 1.75f;
            roof.transform.localScale = new Vector3(2.25f, .1f, 1.9f);
            roof.GetComponent<Renderer>().sharedMaterial = clothMaterial;
            return root;
        }
        void Notify(string value) { notice = value; noticeUntil = UnityEngine.Time.unscaledTime + 4; }
        public void UseFacility(VillageAction action)
        {
            if (action == VillageAction.SupplyForge)
                Notify(state.SupplyForge() ? "交付两份木材，收到 3 枚钱币。" : "需要两份木材。");
            if (action == VillageAction.BuyMeal)
                Notify(state.BuyMeal() ? "花费 2 枚钱币，购得一枚食物。" : "需要 2 枚钱币。");
            if (action == VillageAction.Well)
            { state.Drink(); Notify("你喝了清水，恢复少量精力。"); }
        }
        void Save()
        {
            try { state.Save(SavePath, player.transform.position, player.Yaw); Notify("已保存"); }
            catch (Exception ex) { Notify("保存失败：" + ex.Message); }
        }
        bool Load()
        {
            if (!state.Load(SavePath, validIds)) { Notify("无法读取，当前状态保持不变"); return false; }
            foreach (var item in items) item.gameObject.SetActive(!state.Data.collected.Contains(item.id));
            foreach (var obj in shelters) Destroy(obj);
            shelters.Clear();
            foreach (var data in state.Data.shelters) shelters.Add(MakeShelter(data));
            player.Teleport(state.Data.position, state.Data.yaw);
            Notify("已恢复村庄进度"); return true;
        }
        void OnGUI()
        {
            if (label == null)
            {
                var font = Font.CreateDynamicFontFromOSFont("Microsoft YaHei", 16);
                label = new GUIStyle(GUI.skin.label) { font = font, fontSize = 16, wordWrap = true };
                heading = new GUIStyle(label) { fontSize = 23, fontStyle = FontStyle.Bold };
                GUI.skin.font = font;
            }
            long villageEpoch = JulianCalendar.ToDayNumber(1500, 3, 25) * 1440 + 8 * 60;
            clock.Restore(new ClockSnapshot(villageEpoch + state.Data.minutes, 1, 0));
            GUI.Label(new Rect(22, 18, 390, 35), "托斯卡纳 · 村庄", heading);
            GUI.Label(new Rect(22, 53, 360, 25), DateFormatter.Modern(clock), label);
            GUI.Label(new Rect(Screen.width - 230, 22, 210, 28), "精力  " + state.Data.energy.ToString("0"), label);
            if (focused && !bag && !placing)
                GUI.Label(new Rect(Screen.width / 2 - 100, Screen.height - 100, 240, 35),
                    focused.food ? "E  拾取落果" : "E  拾取枯枝", label);
            if (placing)
                GUI.Label(new Rect(Screen.width / 2 - 160, Screen.height - 140, 360, 40),
                    "小型遮棚  ·  枯枝 " + state.Data.wood + " / 3", label);
            if (UnityEngine.Time.unscaledTime < noticeUntil)
                GUI.Label(new Rect(22, Screen.height - 65, Screen.width - 44, 40), notice, label);
            if (bag || player.MenuOpen)
            {
                GUI.Box(new Rect(20, 98, 300, 310), "");
                GUI.Label(new Rect(36, 114, 260, 32), "行囊", heading);
                GUI.Label(new Rect(36, 159, 260, 74), $"枯枝  {state.Data.wood}\n食物  {state.Data.apples}    钱币  {state.Data.coins}", label);
                if (GUI.Button(new Rect(36, 235, 120, 32), "吃一枚落果"))
                    Notify(state.Eat() ? "吃了一枚落果" : "没有落果");
                if (GUI.Button(new Rect(36, 281, 110, 32), "保存")) Save();
                if (GUI.Button(new Rect(164, 281, 110, 32), "读取")) Load();
                if (GUI.Button(new Rect(36, 338, 238, 32), "返回"))
                { bag = false; player.MenuOpen = false; }
            }
        }
        static void Check(bool ok, string name)
        {
            if (!ok) throw new Exception("VILLAGE_SMOKE_FAIL " + name);
            Debug.Log("VILLAGE_CHECK " + name);
        }
        IEnumerator Start()
        {
            var args = Environment.GetCommandLineArgs();
            int smoke = Array.IndexOf(args, "-villageSmoke");
            if (smoke < 0 || smoke + 1 >= args.Length) yield break;
            player.Testing = true;
            testPath = Path.Combine(Application.temporaryCachePath, "village-smoke-" + Guid.NewGuid() + ".json");
            yield return new WaitForSeconds(.5f);
            for (int i = 0; i < 50; i++) player.Step(Vector2.zero, false, false, .02f);
            var start = player.transform.position;
            for (int i = 0; i < 50; i++) player.Step(Vector2.up, false, false, .02f);
            Check(player.transform.position.z - start.z > 2.5f, "walking");
            start = player.transform.position;
            for (int i = 0; i < 50; i++) player.Step(Vector2.up, true, false, .02f);
            Check(player.transform.position.z - start.z > 5, "running");
            float floor = player.transform.position.y, maxY = floor;
            for (int i = 0; i < 100; i++)
            {
                player.Step(Vector2.zero, false, i == 0, .02f);
                maxY = Mathf.Max(maxY, player.transform.position.y);
            }
            Check(maxY > floor + .6f && Mathf.Abs(player.transform.position.y - floor) < .15f, "jump-and-land");
            var first = items.First(i => !i.food);
            Check(!Collect(first), "remote-pickup-rejected");
            player.Teleport(first.transform.position + Vector3.up * .1f, 0);
            Check(Collect(first) && !Collect(first) && state.Data.wood == 1, "pickup-once");
            for (int i = 0; i < 40; i++) player.Step(Vector2.zero, false, false, .02f);
            Rest(); Check(state.Data.minutes == 30, "rest-no-bed-or-task-required");
            var fruit = items.First(i => i.food);
            player.Teleport(fruit.transform.position + Vector3.up * .1f, 0);
            Check(Collect(fruit) && state.Eat() && state.Data.apples == 0, "food-pickup-and-use");
            player.Teleport(first.transform.position + Vector3.up * .1f, 0);
            var position = player.transform.position;
            Save();
            state.Data.wood = 0; player.Teleport(Vector3.up * 4, 0);
            Check(Load() && state.Data.wood == 1 &&
                Vector3.Distance(player.transform.position, position) < .01f && !first.gameObject.activeSelf,
                "save-world-and-position");
            var expected = JsonUtility.ToJson(state.Data);
            File.WriteAllText(testPath, "{\"version\":99}");
            Check(!Load() && expected == JsonUtility.ToJson(state.Data) &&
                File.ReadAllText(testPath) == "{\"version\":99}", "invalid-save-preserves-memory-disk");
            // The imported detailed house must have real collision geometry.
            Check(FindObjectsByType<MeshCollider>(FindObjectsSortMode.None).Length >= 7, "terrain-and-house-collision");
            player.Teleport(new Vector3(-11, .15f, 8.5f), 180);
            for (int i = 0; i < 80; i++) player.Step(Vector2.up, false, false, .02f);
            Debug.Log("VILLAGE_DOOR_POSITION " + player.transform.position);
            Check(player.transform.position.z < 5.7f, "doorway-enterable");
            yield return new WaitForEndOfFrame();
            Check(Vector3.Distance(cameraView.transform.position, player.transform.position + Vector3.up * 1.55f) < 5.1f,
                "indoor-camera-shortens");
            ScreenCapture.CaptureScreenshot(Path.ChangeExtension(args[smoke + 1], null) + "-interior.png");
            yield return new WaitForSeconds(.5f);
            player.Teleport(new Vector3(-12.7f, .15f, 8.5f), 180);
            for (int i = 0; i < 80; i++) player.Step(Vector2.up, false, false, .02f);
            Check(player.transform.position.z > 6.3f, "wall-blocks-player");
            foreach (var name in new[] { "Residence1", "Residence2", "Residence3",
                "Residence4", "Residence5", "Tavern", "Smithy", "ParishChurch" })
            {
                var building = GameObject.Find(name);
                Check(building && building.GetComponentInChildren<MeshCollider>() &&
                    building.GetComponentInChildren<MeshFilter>().sharedMesh.vertexCount > 500,
                    "architectural-mesh-" + name);
            }
            Check(UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline != null, "urp-active");
            var detailedHome = GameObject.Find("Residence1");
            var entryDoor = detailedHome.GetComponentsInChildren<InteractableObject>()
                .FirstOrDefault(i => i.action == VillageAction.Door);
            Check(entryDoor && entryDoor.movingPart &&
                entryDoor.GetComponent<BoxCollider>(), "residence-independent-door-and-collision");
            player.Teleport(new Vector3(13, .15f, 9.4f), 180);
            for (int i = 0; i < 65; i++) player.Step(Vector2.up, false, false, .02f);
            Debug.Log("RESIDENCE_CLOSED_POSITION " + player.transform.position);
            Check(player.transform.position.z > 7.8f, "residence-closed-door-blocks");
            Check(entryDoor.CanInteract(player), "residence-door-in-interaction-range");
            var closedRotation = entryDoor.movingPart.localRotation;
            entryDoor.Interact(player);
            Check(Quaternion.Angle(closedRotation, entryDoor.movingPart.localRotation) > 95,
                "residence-door-opens-on-hinge");
            for (int i = 0; i < 55; i++) player.Step(Vector2.up, false, false, .02f);
            Debug.Log("RESIDENCE_OPEN_POSITION " + player.transform.position);
            Check(player.transform.position.z < 6.2f && player.transform.position.z > 3,
                "residence-open-door-entry");
            player.Teleport(new Vector3(13, .15f, 6.3f), 0);
            entryDoor.Interact(player);
            Check(Quaternion.Angle(closedRotation, entryDoor.movingPart.localRotation) < .1f,
                "residence-door-closes");
            for (int i = 0; i < 50; i++) player.Step(Vector2.up, false, false, .02f);
            Check(player.transform.position.z < 7.5f, "residence-closed-door-blocks-from-inside");
            entryDoor.Interact(player);
            for (int i = 0; i < 50; i++) player.Step(Vector2.up, false, false, .02f);
            Check(player.transform.position.z > 8.3f, "residence-open-door-exit");
            player.Teleport(new Vector3(15, .15f, 9.4f), 180);
            for (int i = 0; i < 60; i++) player.Step(Vector2.up, false, false, .02f);
            Check(player.transform.position.z > 7.9f, "residence-solid-wall-blocks");
            player.enabled = false;
            cameraView.transform.position = new Vector3(21, 6, 15);
            cameraView.transform.LookAt(new Vector3(13, 1.8f, 5));
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(Path.ChangeExtension(args[smoke + 1], null) + "-residence.png");
            yield return new WaitForSeconds(.5f);
            cameraView.transform.position = new Vector3(13, 1.65f, 7.15f);
            cameraView.transform.LookAt(new Vector3(13, 1.05f, 4));
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(Path.ChangeExtension(args[smoke + 1], null) + "-residence-interior.png");
            yield return new WaitForSeconds(.5f);
            player.enabled = true;
            var skinned = body.GetComponentsInChildren<SkinnedMeshRenderer>()
                .OrderByDescending(r => r.bones.Length).FirstOrDefault();
            Check(skinned && skinned.bones.Length >= 12, "player-skinned-mesh-and-bones");
            var animation = body.GetComponentInChildren<Animator>();
            Check(animation && animation.runtimeAnimatorController, "player-animator-controller");
            Check(body.name == "FarmerDetail" && skinned.bones.Length >= 40,
                "detailed-farmer-integrated");
            Check(Mathf.Abs(player.modelForwardYaw) < .1f, "detailed-farmer-forward-axis");
            Check(animation.runtimeAnimatorController.animationClips.Length >= 3,
                "detailed-farmer-three-motion-clips");
            var thigh = body.GetComponentsInChildren<Transform>()
                .First(t => t.name.EndsWith("LeftUpLeg"));
            animation.SetFloat("Speed", 3.1f);
            animation.Update(.12f);
            var firstPose = thigh.localRotation;
            animation.Update(.24f);
            Check(Quaternion.Angle(firstPose, thigh.localRotation) > 5,
                "farmer-walk-bone-deformation");
            animation.SetFloat("Speed", 0);
            var residents = FindObjectsByType<VillagerRoutine>(FindObjectsSortMode.None);
            Check(residents.Length >= 3, "three-resident-schedule-studies");
            foreach (var resident in residents)
            {
                var interactable = resident.GetComponent<InteractableObject>();
                player.Teleport(resident.transform.position + Vector3.forward, 0);
                Check(interactable.CanInteract(player), "resident-interaction-in-range-" + resident.stableId);
                interactable.Interact(player);
            }
            var economy = new VillageState();
            Check(!economy.SupplyForge() && !economy.BuyMeal(), "trade-rejects-missing-resources");
            economy.Collect("branch_0", false); economy.Collect("branch_1", false);
            Check(economy.SupplyForge() && economy.Data.wood == 0 && economy.Data.coins == 3,
                "forge-supply-reward");
            Check(economy.BuyMeal() && economy.Data.coins == 1 && economy.Data.apples == 1 &&
                economy.Eat(), "trade-food-consumption-loop");
            economy.Save(testPath, Vector3.zero, 0);
            Check(economy.Load(testPath, validIds) && economy.Data.smithDeliveries == 1 &&
                economy.Data.purchasedFood == 1 && economy.Data.coins == 1, "trade-save-roundtrip");
            placement = new Vector3(5, 0, -8); canPlace = true;
            Check(!PlaceShelter(), "building-requires-materials");
            foreach (var branch in items.Where(i => !i.food && i.gameObject.activeSelf).Take(2))
            {
                player.Teleport(branch.transform.position + Vector3.up * .1f, 0);
                Check(Collect(branch), "additional-branch");
            }
            Check(PlaceShelter() && state.Data.wood == 0, "building-consumes-materials");
            Save();
            Check(Load() && state.Data.shelters.Count == 1 && shelters.Count == 1, "placed-facility-roundtrip");
            player.enabled = false;
            cameraView.transform.position = new Vector3(8, 5.6f, 19);
            cameraView.transform.LookAt(new Vector3(0, 4, 32));
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(Path.ChangeExtension(args[smoke + 1], null) + "-church.png");
            yield return new WaitForSeconds(.5f);
            cameraView.transform.position = new Vector3(6, 3, -22);
            cameraView.transform.LookAt(new Vector3(15, 1.5f, -14));
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(Path.ChangeExtension(args[smoke + 1], null) + "-smithy.png");
            yield return new WaitForSeconds(.5f);
            player.Teleport(new Vector3(0, .15f, -14), 0);
            body.rotation = Quaternion.Euler(0, 180, 0);
            cameraView.transform.position = new Vector3(1.8f, 1.45f, -16.7f);
            cameraView.transform.LookAt(player.transform.position + Vector3.up * .95f);
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(Path.ChangeExtension(args[smoke + 1], null) + "-farmer.png");
            yield return new WaitForSeconds(.5f);
            animation.SetFloat("Speed", 3.1f);
            yield return new WaitForSeconds(.2f);
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(Path.ChangeExtension(args[smoke + 1], null) + "-farmer-walk.png");
            yield return new WaitForSeconds(.5f);
            animation.SetFloat("Speed", 0);
            player.enabled = true;
            player.Teleport(new Vector3(0, .15f, -14), 0);
            yield return new WaitForSeconds(.5f);
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(args[smoke + 1]);
            yield return new WaitForSeconds(2);
            File.Delete(testPath);
            if (File.Exists(testPath + ".bak")) File.Delete(testPath + ".bak");
            Debug.Log("VILLAGE_RUNTIME_PASS movement/jump/pickup/rest/save/rejection/collision");
            Application.Quit();
        }
    }
}
