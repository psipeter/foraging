using UnityEngine;

// The tutorial's memory aid (SessionConfig.memoryAid): every bush that has been fully harvested shows what it was like before, so the participant can look back at it while learning what a bush
// pays. It gets its fruit back on the shrunk, darkened canopy and a white number above it with the total it paid (Tree.ShowMemoryAid). A partly harvested bush gets nothing (it is not spent).
// `Enabled` can be switched off while the session runs (a later tutorial step ends the aid): bushes that are spent afterwards get nothing, those that have it keep it. The aid is temporary: it
// takes the memory out of learning. Logged: `memory_aid` (tree_id, total) when a bush gets it (also when a resume restores a spent bush).
public class MemoryAid : MonoBehaviour
{
    private DataLogger _log;

    public static bool Enabled { get; set; }

    public static MemoryAid Create(SessionConfig config, DataLogger log)
    {
        Enabled = config != null && config.MemoryAid;
        if (!Enabled)
        {
            return null;
        }

        var go = new GameObject("MemoryAid");
        var aid = go.AddComponent<MemoryAid>();
        aid._log = log;
        return aid;
    }

    private void OnEnable()
    {
        Tree.OnSpent += HandleSpent;
    }

    private void OnDisable()
    {
        Tree.OnSpent -= HandleSpent;
        Enabled = false;
    }

    private void HandleSpent(Tree tree)
    {
        if (!Enabled)
        {
            return;
        }

        int total = 0;
        int[] rewards = tree.fruitRewards;
        for (int i = 0; rewards != null && i < Mathf.Min(rewards.Length, tree.FruitCount); i++)
        {
            total += rewards[i];
        }

        tree.ShowMemoryAid(total);
        _log?.LogEvent("memory_aid", payload: Json.Obj(("tree_id", tree.treeId), ("total", total)));
    }
}
