using System.Collections.Generic;
using System.Text;

// The play order of an experiment whose sessions are shuffled for every participant (ExperimentConfig.shuffleSessions; docs/SCIENCE.md "Session order"; scripts/session_order.py is the same rule: change both).
// The order is a function of the participant (a returning participant gets the same one, and a reader of the data can recompute it): the seed text is "<participant id>|<experiment code>", hashed with FNV-1a (64 bit)
// into a SplitMix64 stream; a Fisher-Yates shuffle with that stream is redrawn until no two sessions of the same complexity (the name after the underscore without its first letter: PCX_S2 and PCX_M2 are "2") are
// next to each other. When 10000 draws fail the last one stands.
public static class SessionOrder
{
    private const int Attempts = 10000;

    public static List<SessionConfig> Of(IReadOnlyList<SessionConfig> sessions, string participantId, string code)
    {
        var keys = new string[sessions.Count];
        for (int i = 0; i < keys.Length; i++)
        {
            keys[i] = KeyOf(sessions[i] != null ? sessions[i].name : "");
        }

        int[] order = Permutation(keys, (string.IsNullOrEmpty(participantId) ? "local" : participantId) + "|" + code);
        var result = new List<SessionConfig>(sessions.Count);
        for (int i = 0; i < order.Length; i++)
        {
            result.Add(sessions[order[i]]);
        }

        return result;
    }

    public static string KeyOf(string name)
    {
        int underscore = name.IndexOf('_');
        string tail = underscore >= 0 ? name.Substring(underscore + 1) : name;
        return tail.Length > 0 ? tail.Substring(1) : "";
    }

    public static int[] Permutation(string[] keys, string seedText)
    {
        ulong state = Fnv1a(seedText);
        int n = keys.Length;
        var order = new int[n];
        for (int attempt = 0; attempt < Attempts; attempt++)
        {
            for (int i = 0; i < n; i++)
            {
                order[i] = i;
            }

            for (int i = n - 1; i > 0; i--)
            {
                int j = (int)(Next(ref state) % (ulong)(i + 1));
                (order[i], order[j]) = (order[j], order[i]);
            }

            bool ok = true;
            for (int i = 0; i + 1 < n && ok; i++)
            {
                ok = keys[order[i]] != keys[order[i + 1]];
            }

            if (ok)
            {
                break;
            }
        }

        return order;
    }

    private static ulong Fnv1a(string text)
    {
        unchecked
        {
            ulong h = 0xCBF29CE484222325UL;
            foreach (byte b in Encoding.UTF8.GetBytes(text))
            {
                h = (h ^ b) * 0x100000001B3UL;
            }

            return h;
        }
    }

    private static ulong Next(ref ulong state)
    {
        unchecked
        {
            state += 0x9E3779B97F4A7C15UL;
            ulong z = state;
            z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9UL;
            z = (z ^ (z >> 27)) * 0x94D049BB133111EBUL;
            return z ^ (z >> 31);
        }
    }
}
