using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace NewEra.Village
{
    [Serializable] public sealed class PlacedShelter
    {
        public string id;
        public Vector3 position;
        public float yaw;
    }

    [Serializable] public sealed class VillageSave
    {
        public int version;
        public Vector3 position;
        public float yaw;
        public int wood, apples;
        public int coins, smithDeliveries, purchasedFood;
        public float energy = 80;
        public long minutes;
        public List<string> collected = new List<string>();
        public List<PlacedShelter> shelters = new List<PlacedShelter>();
    }

    public sealed class VillageState
    {
        public VillageSave Data { get; private set; } = new VillageSave { version = 1 };
        public bool Collect(string id, bool food)
        {
            if (Data.collected.Contains(id)) return false;
            Data.collected.Add(id);
            if (food) Data.apples++; else Data.wood++;
            return true;
        }
        public bool Eat()
        {
            if (Data.apples == 0) return false;
            Data.apples--;
            Data.energy = Mathf.Min(100, Data.energy + 12);
            return true;
        }
        public void Rest() { Data.minutes += 30; Data.energy = Mathf.Min(100, Data.energy + 20); }
        public bool SupplyForge()
        {
            if (Data.wood < 2 || Data.smithDeliveries >= 1000) return false;
            Data.wood -= 2; Data.coins += 3; Data.smithDeliveries++;
            return true;
        }
        public bool BuyMeal()
        {
            if (Data.coins < 2 || Data.purchasedFood >= 1000) return false;
            Data.coins -= 2; Data.apples++; Data.purchasedFood++;
            return true;
        }
        public void Drink() { Data.energy = Mathf.Min(100, Data.energy + 3); }
        public void Save(string path, Vector3 position, float yaw)
        {
            Data.position = position; Data.yaw = yaw;
            var temp = path + ".tmp";
            File.WriteAllText(temp, JsonUtility.ToJson(Data, true));
            if (File.Exists(path)) File.Replace(temp, path, path + ".bak");
            else File.Move(temp, path);
        }
        public bool Load(string path, HashSet<string> validIds)
        {
            try
            {
                var candidate = JsonUtility.FromJson<VillageSave>(File.ReadAllText(path));
                if (candidate == null || candidate.version != 1 || !Finite(candidate.position) ||
                    Mathf.Abs(candidate.position.x) > 125 || Mathf.Abs(candidate.position.z) > 125 ||
                    candidate.position.y < -5 || candidate.position.y > 70 ||
                    !float.IsFinite(candidate.yaw) || !float.IsFinite(candidate.energy) ||
                    candidate.energy < 0 || candidate.energy > 100 || candidate.minutes < 0 ||
                    candidate.minutes > 144000000 || candidate.wood < 0 || candidate.apples < 0 ||
                    candidate.wood > validIds.Count || candidate.apples > validIds.Count + 1000 ||
                    candidate.coins < 0 || candidate.coins > 3000 ||
                    candidate.smithDeliveries < 0 || candidate.smithDeliveries > 1000 ||
                    candidate.purchasedFood < 0 || candidate.purchasedFood > 1000 ||
                    candidate.collected == null || candidate.shelters == null || candidate.shelters.Count > 64)
                    return false;
                var ids = new HashSet<string>();
                foreach (var id in candidate.collected)
                    if (id == null || !validIds.Contains(id) || !ids.Add(id)) return false;
                if (candidate.wood + candidate.apples > candidate.collected.Count + candidate.purchasedFood ||
                    candidate.coins != candidate.smithDeliveries * 3 - candidate.purchasedFood * 2 ||
                    candidate.smithDeliveries * 2 + candidate.wood > candidate.collected.Count)
                    return false;
                ids.Clear();
                foreach (var shelter in candidate.shelters)
                    if (shelter == null || string.IsNullOrEmpty(shelter.id) || !ids.Add(shelter.id) ||
                        !Finite(shelter.position) || Mathf.Abs(shelter.position.x) > 115 ||
                        Mathf.Abs(shelter.position.z) > 115 || shelter.position.y < -3 ||
                        shelter.position.y > 60 || !float.IsFinite(shelter.yaw)) return false;
                Data = candidate;
                return true;
            }
            catch { return false; }
        }
        static bool Finite(Vector3 p) => float.IsFinite(p.x) && float.IsFinite(p.y) && float.IsFinite(p.z);
    }
}
