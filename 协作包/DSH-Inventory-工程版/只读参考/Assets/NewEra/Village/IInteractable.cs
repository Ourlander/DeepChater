using UnityEngine;

namespace NewEra.Village
{
    public interface IInteractable
    {
        string Prompt { get; }
        Transform Anchor { get; }
        bool CanInteract(VillagePlayer player);
        void Interact(VillagePlayer player);
    }
}
