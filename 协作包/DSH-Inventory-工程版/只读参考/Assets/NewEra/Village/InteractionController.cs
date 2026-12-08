using UnityEngine;
using EngineTime = UnityEngine.Time;

namespace NewEra.Village
{
    public sealed class InteractionController : MonoBehaviour
    {
        public VillagePlayer player;
        public IInteractable Focus { get; private set; }
        readonly Collider[] nearby = new Collider[48];
        float nextScan, noticeUntil;
        string notice;
        GUIStyle style;
        public void Show(string message) { notice = message; noticeUntil = EngineTime.unscaledTime + 5; }
        void Update()
        {
            if (!player || player.Testing || player.MenuOpen) { Focus = null; return; }
            if (EngineTime.time >= nextScan)
            {
                nextScan = EngineTime.time + .12f;
                Focus = null;
                float best = float.MaxValue;
                int count = Physics.OverlapSphereNonAlloc(player.transform.position + Vector3.up,
                    2.5f, nearby, ~0, QueryTriggerInteraction.Collide);
                for (int i = 0; i < count; i++)
                {
                    var candidate = nearby[i].GetComponentInParent<IInteractable>();
                    if (candidate == null || !candidate.CanInteract(player)) continue;
                    Vector3 target = candidate.Anchor.position + Vector3.up * .9f;
                    Vector3 from = player.transform.position + Vector3.up * 1.25f;
                    if (Physics.Linecast(from, target, out var hit, ~(1 << 2), QueryTriggerInteraction.Ignore) &&
                        hit.collider.GetComponentInParent<IInteractable>() != candidate) continue;
                    float distance = (target - from).sqrMagnitude;
                    if (distance >= best) continue;
                    best = distance; Focus = candidate;
                }
            }
            if (Input.GetKeyDown(KeyCode.E)) Focus?.Interact(player);
        }
        void OnGUI()
        {
            if (style == null) style = new GUIStyle(GUI.skin.label)
            {
                font = Font.CreateDynamicFontFromOSFont("Microsoft YaHei", 17),
                fontSize = 17, wordWrap = true
            };
            if (Focus != null)
                GUI.Label(new Rect(Screen.width / 2 - 150, Screen.height - 105, 300, 48),
                    "E  " + Focus.Prompt, style);
            if (EngineTime.unscaledTime < noticeUntil)
                GUI.Label(new Rect(24, Screen.height - 145, Mathf.Min(600, Screen.width - 48), 70), notice, style);
        }
    }
}
