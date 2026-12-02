using UnityEngine;

// The participant's counterbalance group, A or B (docs/SCIENCE.md, "Counterbalance"): which of an experiment's two session lists is played (`ExperimentConfig.SessionsFor`).
// The server assigns it when a participant first logs in and returns it at every login (`ParticipantSession.ServerGroup`; null for a participant from before the groups).
// A developer can override it: in a development build in a browser ?group=B, in the Editor the Foraging.Group editor preference ("A" or "B"). Without a server, and for a null
// group, A is played.
public static class StudyGroup
{
    public const string A = "A", B = "B";

    // The group to play, and where it came from ("override", "server" or "default"; logged with the session).
    public static string Current(out string source)
    {
        string over = Override();
        if (over != null)
        {
            source = "override";
            return over;
        }

        string server = Normalize(ParticipantSession.ServerGroup);
        source = server != null ? "server" : "default";
        return server ?? A;
    }

    public static string Current() => Current(out _);

    public static string Normalize(string group)
    {
        return group == A || group == B ? group : null;
    }

    private static string Override()
    {
#if UNITY_EDITOR
        string editor = Normalize(UnityEditor.EditorPrefs.GetString("Foraging.Group", ""));
        if (editor != null)
        {
            return editor;
        }
#endif
        return Debug.isDebugBuild ? Normalize(OnlineSettings.UrlParameter("group")) : null;      // a link must not choose the group of a real participant: development builds only
    }
}
