using UnityEngine;

namespace NewEra.Village
{
    public enum VillageAction { Talk, Well, Door, Seat, SupplyForge, BuyMeal }

    public sealed class InteractableObject : MonoBehaviour, IInteractable
    {
        public VillageAction action;
        public string displayName;
        [TextArea] public string response;
        public Transform movingPart;
        public Vector3 closedAngles, openAngles = new Vector3(0, 100, 0);
        public Transform seat;
        bool opened;
        public string Prompt => action == VillageAction.Door ?
            (opened ? "关门" : "开门") : displayName;
        public Transform Anchor => transform;
        public bool CanInteract(VillagePlayer player) => isActiveAndEnabled &&
            Vector3.Distance(player.transform.position, transform.position) < 2.4f;
        public void Interact(VillagePlayer player)
        {
            if (!CanInteract(player)) return;
            var session = FindFirstObjectByType<VillageSession>();
            if (action == VillageAction.SupplyForge || action == VillageAction.BuyMeal ||
                action == VillageAction.Well)
            {
                session?.UseFacility(action);
                return;
            }
            if (action == VillageAction.Door && movingPart)
            {
                opened = !opened;
                movingPart.localEulerAngles = opened ? openAngles : closedAngles;
                Physics.SyncTransforms();
            }
            if (action == VillageAction.Seat && seat) player.ToggleSeat(seat);
            var villager = GetComponent<VillagerRoutine>();
            if (villager) villager.Interrupt(8);
            FindFirstObjectByType<InteractionController>()?.Show(response);
        }
    }
}
