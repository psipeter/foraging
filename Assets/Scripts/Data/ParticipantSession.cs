using System;
using System.Collections;
using UnityEngine;
using UnityEngine.Networking;

// One experiment's standing for the logged-in participant, as `participant-start` reports it (supabase/migrations/20261106000000_experiments.sql, server.menu).
[Serializable]
public class ExperimentStanding
{
    public string code;
    public string title;
    public int n_sessions;
    public string status;            // none, in_progress, finished, terminated
    public int sessions_done;
    public float session_progress;   // how far through its current unfinished session the participant is, 0 to 1 (the foraging clock over the session's length)
    public float session_foraging_seconds;   // the foraging clock of that session (the logged clock less the time held in selection breaks)
    public int session_rankings;            // the selection breaks it has ended (an interrupted one is not counted)
    public float points;             // the score of its completed sessions plus its selection bonuses, practice left out
    public bool unlocked;            // the prerequisites are finished (the server enforces it when the run starts)
}

[Serializable]
public class LoginReply
{
    public bool needs_consent;       // the server holds no consent of this version for the ID: sign, then log in again with the signature
    public string participant_id;
    public string token;
    public ExperimentStanding[] experiments;
    public string code_confirmed_at;  // when the participant pressed Continue after entering the completion code on Prolific (empty: not yet)
    public string cashed_out_at;      // when the participant cashed out (empty: not yet); afterwards no run starts or resumes
    public string completion_code;    // the shared completion code, once a study that carries one is finished (empty before)
    public string study_group;        // the counterbalance group, "A" or "B" (empty for a participant from before the groups)
}

// What `run-start` returns for an experiment: a run to play (a token, and a resume to continue where the participant stopped) or, for a
// finished experiment, its status and completion code.
[Serializable]
public class RunReply
{
    public string run_id;
    public string token;
    public string status;
    public string experiment;
    public bool has_resume;          // `resume` is a nested object, which JsonUtility cannot leave null: this says whether it was sent
    public ResumeReply resume;
    public string completion_code;
}

// The participant who is logged in, kept across the scene reloads between the menu and the game (the Boot scene is the menu). The login gives
// a participant token (the menu and starting runs); each experiment's run has its own token. Reset only when the player starts.
public static class ParticipantSession
{
    public static string ProlificId;
    public static string ConsentVersion;       // the consent text's version the game holds (null: no consent is asked)
    public static string ParticipantId;
    public static string Token;
    public static ExperimentStanding[] Standings;
    public static string CompletionCode;       // the shared Prolific code (null until a study that carries one is finished)
    public static bool CodeConfirmed;          // the participant said the code was entered on Prolific (the menu's Continue)
    public static bool CashedOut;              // the participant asked for the bonus: the menu is closed
    public static string ServerGroup;          // the counterbalance group the server assigned (null: none; `StudyGroup.Current` is what to play)

    // The run the menu started, for DataPipeline to adopt when the game scene loads (null: no run, the game records locally only).
    public static RunReply PendingRun;

    // The id a session order is seeded with (`SessionOrder`): the participant id the server returned, else the Prolific id; empty offline.
    public static string OrderSeedId() => !string.IsNullOrEmpty(ParticipantId) ? ParticipantId : ProlificId;

    public static bool LoggedIn => !string.IsNullOrEmpty(Token);

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
    private static void Reset()
    {
        ProlificId = ConsentVersion = ParticipantId = Token = null;
        Standings = null;
        CompletionCode = null;
        CodeConfirmed = CashedOut = false;
        ServerGroup = null;
        PendingRun = null;
    }

    private static string BuildJson(BuildInfo build)
    {
        return Json.Obj(("commit", build?.commit), ("dirty", build != null ? (object)build.dirty : false),
            ("platform", Application.platform.ToString()), ("unity_version", Application.unityVersion));
    }

    // Logs the participant in (a returning ID gets a fresh token and the menu). `consent` is null for a participant who has signed this version
    // already or when no consent is asked; the reply says `needs_consent` when it is missing.
    public static IEnumerator Login(OnlineSettings settings, string pid, string consentVersion, ConsentRecord consent, Action<LoginReply> done, Action<string> failed)
    {
        string body = Json.Obj(("build", new Json.Raw(BuildJson(BuildInfo.Read()))), ("prolific_pid", pid),
            ("study_id", OnlineSettings.UrlParameter("STUDY_ID")), ("session_id", OnlineSettings.UrlParameter("SESSION_ID")),
            ("consent_version", consent == null ? consentVersion : null),
            ("consent", consent != null ? new Json.Raw(Json.Obj(("version", consent.version), ("signature", consent.signature), ("at", consent.at))) : null));
        yield return HttpSink.Call(settings.url, settings.apikey, "participant-start", System.Text.Encoding.UTF8.GetBytes(body), request =>
        {
            if (request.result != UnityWebRequest.Result.Success)
            {
                failed("The server did not accept this version of the game (" + HttpSink.Describe(request) + ").");
                return;
            }

            LoginReply reply = JsonUtility.FromJson<LoginReply>(request.downloadHandler.text);
            if (!reply.needs_consent)
            {
                ProlificId = pid;
                ConsentVersion = consentVersion;
                ParticipantId = reply.participant_id;
                Token = reply.token;
                Standings = reply.experiments ?? new ExperimentStanding[0];
                CompletionCode = string.IsNullOrEmpty(reply.completion_code) ? null : reply.completion_code;
                CodeConfirmed = !string.IsNullOrEmpty(reply.code_confirmed_at);
                CashedOut = !string.IsNullOrEmpty(reply.cashed_out_at);
                ServerGroup = StudyGroup.Normalize(reply.study_group);
            }

            done(reply);
        });
    }

    // Logs in again as the same participant: a new token and the menu as it stands now (after an experiment, or a return to the menu).
    public static IEnumerator Refresh(OnlineSettings settings, Action<LoginReply> done, Action<string> failed)
    {
        return Login(settings, ProlificId, ConsentVersion, null, done, failed);
    }

    // Starts (or continues) the participant's run of an experiment.
    // `expectedSessions`: the number of sessions of a reduced run (RunModes.ExpectedSessions); null for a full one.
    public static IEnumerator StartRun(OnlineSettings settings, string experiment, int? expectedSessions, Action<RunReply> done, Action<string> failed)
    {
        string body = expectedSessions.HasValue
            ? Json.Obj(("build", new Json.Raw(BuildJson(BuildInfo.Read()))), ("participant_id", ParticipantId), ("participant_token", Token), ("experiment", experiment),
                ("expected_sessions", expectedSessions.Value))
            : Json.Obj(("build", new Json.Raw(BuildJson(BuildInfo.Read()))), ("participant_id", ParticipantId), ("participant_token", Token), ("experiment", experiment));
        yield return HttpSink.Call(settings.url, settings.apikey, "run-start", System.Text.Encoding.UTF8.GetBytes(body), request =>
        {
            if (request.result != UnityWebRequest.Result.Success)
            {
                failed("The server did not start this experiment (" + HttpSink.Describe(request) + ").");
                return;
            }

            done(JsonUtility.FromJson<RunReply>(request.downloadHandler.text));
        });
    }

    // The participant's feedback on an experiment's run (the participant token authorizes it also after the run is finished).
    public static IEnumerator SendFeedback(OnlineSettings settings, string runId, string text, Action<bool> done)
    {
        byte[] body = System.Text.Encoding.UTF8.GetBytes(Json.Obj(("run_id", runId), ("token", Token), ("text", text)));
        yield return HttpSink.Call(settings.url, settings.apikey, "feedback", body, request => done(request.result == UnityWebRequest.Result.Success));
    }

    // The participant says the completion code was entered on Prolific (the menu's Continue): unlocks the optional studies and cash out.
    public static IEnumerator ConfirmCode(OnlineSettings settings, Action<bool> done) => ParticipantCall(settings, "confirm-code", done);

    // The participant asks for the bonus: the server closes the menu (no run starts or resumes afterwards).
    public static IEnumerator CashOut(OnlineSettings settings, Action<bool> done) => ParticipantCall(settings, "cash-out", done);

    private static IEnumerator ParticipantCall(OnlineSettings settings, string function, Action<bool> done)
    {
        byte[] body = System.Text.Encoding.UTF8.GetBytes(Json.Obj(("participant_id", ParticipantId), ("participant_token", Token)));
        yield return HttpSink.Call(settings.url, settings.apikey, function, body, request => done(request.result == UnityWebRequest.Result.Success));
    }
}
