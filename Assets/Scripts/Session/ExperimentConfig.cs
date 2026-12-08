using System.Collections.Generic;
using UnityEngine;

// One experiment: a titled progression of sessions (sessions, in play order). The game's menu lists the
// experiments; the one chosen supplies GameManager's session list. `code` is the prefix of every asset and generated file of the experiment
// (CF_S1.asset, CF_I1.asset, Experiments/CF/CF_S1_seed201.world) and the experiment's key in the online database; `title` is what participants read.
// A title can change at any time (and its database row with it); changing the code means renaming the assets and generated files and the database rows.
[CreateAssetMenu(fileName = "Experiment", menuName = "Foraging/Experiment", order = 0)]
public class ExperimentConfig : ScriptableObject
{
    [Tooltip("Short key: the prefix of the experiment's assets and the folder of its generated files (Assets/StreamingAssets/Experiments/<code>/). Letters and digits only.")]
    [SerializeField] private string code = "";
    [Tooltip("The name the menu shows.")]
    [SerializeField] private string title = "";
    [Tooltip("Experiment codes a participant must have finished before this one unlocks (also enforced by the server).")]
    [SerializeField] private string[] requires = new string[0];
    [Tooltip("The sessions in play order. Every session's asset name starts with the code and an underscore.")]
    [SerializeField] private List<SessionConfig> sessions = new List<SessionConfig>();
    [Tooltip("Group B's sessions in play order (the mirrored value maps, `scripts/counterbalance.py`); empty: group B plays `sessions` too. The server assigns the group at the first login (`StudyGroup`).")]
    [SerializeField] private List<SessionConfig> sessionsB = new List<SessionConfig>();
    [Tooltip("Play the sessions in an order drawn for each participant (`SessionOrder`: seeded by the participant, the same on a resume, no two sessions of one complexity next to each other) instead of the list's order. PCX: every participant plays all six sessions.")]
    [SerializeField] private bool shuffleSessions = false;
    [Tooltip("Whether the points earned here are added to the total the menu and the completion screens show. Off for a tutorial or other practice, whose points pay nothing.")]
    [SerializeField] private bool countsTowardTotal = true;

    [Header("What the menu tells participants before they start")]
    [Tooltip("How long the experiment takes, in minutes. 0: worked out from the sessions (their durations plus 20 s for each scheduled selection). Replace by the measured median once pilot data exist.")]
    [SerializeField] private float estimatedMinutes = 0f;
    [Tooltip("The points a typical participant earns in it (shown as \"~N\"). 0: not known, shown as a dash. PLACEHOLDER until pilot data exist.")]
    [SerializeField] private float typicalPoints = 0f;
    [Tooltip("The menu's Payment column, in dollars: what completing the experiment pays. Shown as \"$a fixed\". 0 here and in the bonus: a dash. The menu only displays it (Prolific pays): it must match the study page.")]
    [SerializeField] private float paymentFinish = 0f;
    [Tooltip("The bonus in dollars for each `paymentBonusPoints` points earned (shown as \"$b per 100 points\").")]
    [SerializeField] private float paymentBonus = 0f;
    [Tooltip("The points one bonus amount is paid for.")]
    [SerializeField] private float paymentBonusPoints = 100f;

    public string Code => code;
    public string Title => title;
    public IReadOnlyList<string> Requires => requires;
    public List<SessionConfig> Sessions => sessions;
    public List<SessionConfig> SessionsB => sessionsB;

    // The sessions a counterbalance group plays: group B's list when it has one, else `sessions` (group A's, and everyone's for an experiment that is not counterbalanced).
    public List<SessionConfig> SessionsFor(string group)
    {
        return group == StudyGroup.B && sessionsB.Count > 0 ? sessionsB : sessions;
    }

    public bool ShuffleSessions => shuffleSessions;

    // The sessions in the order this participant plays them: `SessionsFor(group)`, shuffled by `SessionOrder` when `shuffleSessions` is set.
    public List<SessionConfig> PlayOrderFor(string group, string participantId)
    {
        List<SessionConfig> listed = SessionsFor(group);
        return shuffleSessions ? SessionOrder.Of(listed, participantId, code) : listed;
    }

    public int SessionCount => sessions.Count;
    public bool CountsTowardTotal => countsTowardTotal;
    public float TypicalPoints => typicalPoints;
    public float PaymentFinish => paymentFinish;
    public float PaymentBonus => paymentBonus;
    public float PaymentBonusPoints => paymentBonusPoints;


    // The minutes the menu quotes: the stated estimate, else MinutesOf the sessions.
    public float EstimatedMinutes => estimatedMinutes > 0f ? estimatedMinutes : MinutesOf(sessions, 1f);

    // What the menu's total time and time left assume each selection takes (PI, 2026-11-30): a selection is quick (the pilots' take about 20 s) and its time varies, so one allowance per scheduled selection.
    public const float SelectionAllowanceSeconds = 20f;

    // The time of the sessions, `shortFactor` as RunModes.Short applies it: the foraging seconds plus SelectionAllowanceSeconds for each scheduled selection, rounded to the nearest minute (at least 1).
    public static float MinutesOf(IList<SessionConfig> list, float shortFactor)
    {
        float seconds = 0f;
        foreach (SessionConfig session in list)
        {
            seconds += SessionSeconds(session, shortFactor);
        }

        return Mathf.Max(1f, Mathf.Round(seconds / 60f));
    }

    // A session's time as the menu counts it: its foraging time and the allowance for its scheduled selections. The menu's bar and time left are measured against it.
    private static float SessionSeconds(SessionConfig session, float shortFactor)
    {
        return session == null ? 0f : RunModes.SessionSeconds(session, shortFactor) + session.SelectionTimes.Length * SelectionAllowanceSeconds * Mathf.Min(shortFactor, 1f);
    }

    // The share of an experiment's foraging time a run has behind it: its finished sessions in full, and the session under way by its foraging clock.
    public static float Progress(IList<SessionConfig> list, int sessionsDone, float foragingSeconds, float shortFactor)
    {
        float total = 0f;
        foreach (SessionConfig session in list)
        {
            total += SessionSeconds(session, shortFactor);
        }

        return total > 0f ? Mathf.Clamp01(1f - SecondsLeft(list, sessionsDone, foragingSeconds, shortFactor) / total) : 0f;
    }

    // The seconds a run still needs, for the menu's "time left": every session not finished (foraging and the selection allowance), less what the session under way has behind it.
    public static float SecondsLeft(IList<SessionConfig> list, int sessionsDone, float foragingSeconds, float shortFactor)
    {
        float seconds = 0f;
        for (int i = Mathf.Max(sessionsDone, 0); i < list.Count; i++)
        {
            if (list[i] == null)
            {
                continue;
            }

            float most = SessionSeconds(list[i], shortFactor);
            if (i != sessionsDone)
            {
                seconds += most;
                continue;
            }

            // the session under way: its foraging seconds left, and the allowance for the selections still to come (those scheduled after the foraging clock now)
            float done = Mathf.Max(foragingSeconds, 0f), remainingSelections = 0f;
            foreach (float time in list[i].SelectionTimes)
            {
                remainingSelections += time * Mathf.Min(shortFactor, 1f) > done ? 1f : 0f;
            }

            seconds += Mathf.Max(RunModes.SessionSeconds(list[i], shortFactor) - done, 0f) + remainingSelections * SelectionAllowanceSeconds * Mathf.Min(shortFactor, 1f);
        }

        return seconds;
    }

    // The StreamingAssets files a session reads: its world, its selection pool and its instruction text.
    public static List<string> FilesOf(SessionConfig session)
    {
        var files = new List<string>();
        if (session == null)
        {
            return files;
        }

        files.Add(WorldData.PathFor(session));
        if (session.SelectionEvery > 0 || session.SelectionTimes.Length > 0)
        {
            files.Add(WorldData.SelectionPoolPathFor(session));
        }

        if (!string.IsNullOrEmpty(session.InstructionsFile))
        {
            files.Add(session.InstructionsFile);
        }

        if (!string.IsNullOrEmpty(session.HintsFile))
        {
            files.Add(session.HintsFile);
        }

        return files;
    }

    // The files to have before the experiment starts: every session's of the participant's counterbalance group (the browser downloads them when the experiment is chosen).
    public List<string> FilesToStart()
    {
        var files = new List<string>();
        List<SessionConfig> played = SessionsFor(StudyGroup.Current());
        for (int i = 0; i < played.Count; i++)
        {
            files.AddRange(FilesOf(played[i]));
        }

        return files;
    }
}
