using System.Collections;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;

// The first scene of a build, and the experiment menu: the game returns here between experiments. It fetches the StreamingAssets files into memory in a
// browser (StreamingData), logs the participant in when the build uploads (online.json: the ID screen, the consent screen when the server holds no
// signature of this text's version, ConsentScreen), shows the menu of experiments (MenuScreen) and, for the one chosen, starts its run on the server
// and loads the game scene with that experiment's sessions (GameManager.BeginExperiment). In a browser a click then starts the pointer lock and the
// audio, which need a user gesture. It does not request fullscreen: changing the canvas size from inside the game left the picture black (real browser,
// and a headless reproduction); the participant may use the page's own fullscreen button.
// Without a server (the Editor, a lab build) the menu offers every experiment of the catalog; the Editor's Foraging > Experiments window, or -experiment
// <code> on a standalone build's command line, plays one without the menu.
public class Bootstrap : MonoBehaviour
{
    [SerializeField] private string gameScene = "SampleScene";

    private static bool _directPlayed;
    private StatusScreen _status;
    private OnlineSettings _settings;
    private ExperimentCatalog _catalog;
    private bool _failed;

    private void Start()
    {
        StartCoroutine(Run());
    }

    private IEnumerator Run()
    {
        UiStyle.BootBackdrop();
        _status = StatusScreen.Show();
        if (StreamingData.NeedsPreload)
        {
            if (!StreamingData.Loaded)
            {
                string failure = null;
                _status.Set("Foraging study", "Loading", "Getting the game ready.", 0f);
                yield return StreamingData.Preload(p => _status.Set("Foraging study", "Loading", "Getting the game ready.", p), reason => failure = reason);
                if (failure != null)
                {
                    Fail(failure);
                    yield break;
                }
            }

            if (FindAnyObjectByType<PointerLockGuard>() == null)
            {
                var guard = new GameObject("PointerLockGuard", typeof(PointerLockGuard));
                DontDestroyOnLoad(guard);
            }

            PointerLockGuard.Suspended = true;       // the menu needs the mouse
        }

        Music.PlayMenu();                                                // a browser starts the sound at the first click
        _settings = OnlineSettings.Load();
        _catalog = ExperimentCatalog.Load();
        if (_catalog == null)
        {
            Debug.LogWarning("Bootstrap: no Resources/ExperimentCatalog asset; playing the scene's default experiment.");
            SceneManager.LoadScene(gameScene);
            yield break;
        }

        string direct = _settings.Active || _directPlayed ? null : DirectExperiment();      // an experiment played directly ends in the menu, not again
        if (direct != null)
        {
            _directPlayed = true;
            ExperimentConfig chosen = _catalog.Find(direct);
            if (chosen == null)
            {
                _status.Set("Foraging study", "No such experiment", $"There is no experiment \"{direct}\" in the catalog.");
                yield break;
            }

            yield return Begin(chosen);
            yield break;
        }

        if (_settings.Active)
        {
            yield return ParticipantSession.LoggedIn ? Refresh() : LogIn();
            if (_failed)
            {
                yield break;
            }
        }

        while (true)
        {
            _status.Hide();
            bool consentLink = StreamingData.Exists(ConsentScreen.File);
            MenuFlow flow = _settings.Active ? MenuFlow.For(ParticipantSession.Standings, _catalog) : null;
            MenuScreen menu = _settings.Active
                ? MenuScreen.Show(MenuScreen.OnlineRows(ParticipantSession.Standings, _catalog, flow), "Signed in as " + ParticipantSession.ProlificId, "", consentLink, flow)
                : MenuScreen.Show(MenuScreen.OfflineRows(_catalog), "No data server: the data is saved on this computer only.", "", consentLink);
            yield return new WaitUntil(() => menu.Done);
            if (menu.ChosenCode == MenuScreen.ConsentCode)
            {
                ConsentScreen consent = ConsentScreen.ShowView(_settings.Active);
                yield return new WaitUntil(() => consent.Done);
                continue;
            }

            if (menu.ChosenCode == MenuScreen.ContinueCode || menu.ChosenCode == MenuScreen.CashOutCode)
            {
                bool cashOut = menu.ChosenCode == MenuScreen.CashOutCode;
                if (cashOut)
                {
                    CashOutScreen page = CashOutScreen.Show();
                    yield return new WaitUntil(() => page.Done);
                    if (!page.Confirmed)
                    {
                        continue;
                    }
                }

                _status.Set("Foraging study", "Connecting", "Reaching the server.");
                bool ok = false;
                yield return cashOut ? ParticipantSession.CashOut(_settings, r => ok = r) : ParticipantSession.ConfirmCode(_settings, r => ok = r);
                if (!ok)
                {
                    Fail("The server did not accept this step.");
                    yield break;
                }

                yield return Refresh();
                if (_failed)
                {
                    yield break;
                }

                continue;
            }

            ExperimentConfig experiment = _catalog.Find(menu.ChosenCode);

            if (!_settings.Active)
            {
                yield return Begin(experiment);
                yield break;
            }

            _status.Set("Foraging study", "Connecting", "Reaching the server.");
            RunReply run = null;
            string error = null;
            yield return ParticipantSession.StartRun(_settings, menu.ChosenCode, experiment != null ? RunModes.ExpectedSessions(experiment.SessionsFor(StudyGroup.Current())) : null, r => run = r, e => error = e);
            if (error != null)
            {
                Fail(error);
                yield break;
            }

            if (run.status == "in_progress" && !string.IsNullOrEmpty(run.token) && experiment != null)
            {
                ParticipantSession.PendingRun = run;
                yield return Begin(experiment);
                yield break;
            }

            if (run.status == "finished")
            {
                _status.Hide();                                          // the completion screen is translucent: the "Connecting" box must not show through it
                yield return ShowCompleted(menu.ChosenCode, run);
            }

            yield return Refresh();
            if (_failed)
            {
                yield break;
            }
        }
    }

    // The ID screen, then (when the server has no signature of the consent text's version for that ID) the consent screen.
    private IEnumerator LogIn()
    {
        // A browser build asks for consent; a lab build with an ID on its command line does not (and skips the ID screen).
        if (StreamingData.NeedsPreload && !StreamingData.Exists(ConsentScreen.File))
        {
            Fail("This build has no consent text.");                // a browser build must not skip consent silently
            yield break;
        }

        string version = StreamingData.NeedsPreload ? ConsentScreen.ReadVersion() : null;
        string pid = _settings.prolificPid;
        if (StreamingData.NeedsPreload || string.IsNullOrEmpty(pid))
        {
            _status.Hide();
            ConsentScreen idScreen = ConsentScreen.ShowId(pid);
            yield return new WaitUntil(() => idScreen.Done);
            pid = idScreen.ParticipantId;
        }

        _status.Set("Foraging study", "Connecting", "Reaching the server.");
        LoginReply reply = null;
        string error = null;
        yield return ParticipantSession.Login(_settings, pid, version, null, r => reply = r, e => error = e);
        if (error == null && reply.needs_consent)
        {
            _status.Hide();
            ConsentScreen consentScreen = ConsentScreen.ShowConsent();
            yield return new WaitUntil(() => consentScreen.Done);
            _status.Set("Foraging study", "Connecting", "Reaching the server.");
            yield return ParticipantSession.Login(_settings, pid, version, consentScreen.Consent, r => reply = r, e => error = e);
        }

        if (error == null && !ParticipantSession.LoggedIn)
        {
            error = "The server did not log you in.";
        }

        if (error != null)
        {
            Fail(error);
        }
    }

    // After an experiment, or a view of a finished one: log in again for a fresh token and the menu as it stands now.
    private IEnumerator Refresh()
    {
        _status.Set("Foraging study", "Connecting", "Reaching the server.");
        string error = null;
        yield return ParticipantSession.Refresh(_settings, r => { }, e => error = e);
        if (error != null)
        {
            Fail(error);
        }
    }

    private void Fail(string reason)
    {
        _failed = true;
        _status.Set("Something went wrong", "We could not continue", reason + "\n\nPlease reload the page. If this continues, contact the researcher.");
    }

    // A finished experiment's screen: its points, the completion code (on the study that carries it, as when it finished), the optional feedback box and the way back to the menu.
    private IEnumerator ShowCompleted(string code, RunReply run)
    {
        ExperimentStanding standing = System.Array.Find(ParticipantSession.Standings, s => s.code == code);
        string title = standing != null ? standing.title : code;
        ExperimentConfig config = _catalog.Find(code);
        bool counts = config == null || config.CountsTowardTotal;
        float points = standing != null ? standing.points : 0f;

        bool back = false;
        CompletionScreen screen = null;
        bool codeShown = counts && MenuFlow.CarriesCode(code, ParticipantSession.Standings, _catalog);
        screen = CompletionScreen.Show(title, counts ? points : (float?)null, run.completion_code, codeShown,
            text => StartCoroutine(ParticipantSession.SendFeedback(_settings, run.run_id, text, ok =>
                screen.SetStatus(ok ? "Thank you, your feedback was saved." : "Your feedback could not be sent. You can try again.", false))),
            () => back = true);
        yield return new WaitUntil(() => back);
        Destroy(screen.gameObject);
    }

    // The game scene with the experiment's sessions. In a browser the menu click is the user gesture that pointer lock and audio need, so it captures the mouse here.
    private IEnumerator Begin(ExperimentConfig experiment)
    {
        GameManager.BeginExperiment(experiment);
        Music.Stop();
        if (StreamingData.NeedsPreload)
        {
            // The click that chose the experiment is the gesture that captures the mouse; the capture is asked for now and holds through the loading.
            PointerLockGuard.Request();
            PointerLockGuard.Suspended = false;
            // The experiment's files (its worlds, selection pools and instruction texts) are fetched now, not with the common ones at the start.
            string failure = null;
            _status.Set("Getting ready", experiment.Title, "Loading the worlds for this experiment.", 0f);
            yield return StreamingData.Fetch(experiment.FilesToStart(), p => _status.Set("Getting ready", experiment.Title, "Loading the worlds for this experiment.", p), reason => failure = reason);
            if (failure != null)
            {
                PointerLockGuard.Suspended = true;          // the error screen needs the mouse
                Fail(failure);
                yield break;
            }
        }

        SceneManager.LoadScene(gameScene);
    }

    // The experiment to play without the menu: the Editor's Foraging > Experiments window (an EditorPref) or -experiment <code> on a standalone build.
    public static string DirectExperiment()
    {
#if UNITY_EDITOR
        string code = UnityEditor.EditorPrefs.GetString("Foraging.Experiment", "");
        if (!string.IsNullOrEmpty(code))
        {
            return code;
        }
#endif
        if (Debug.isDebugBuild && Application.platform == RuntimePlatform.WebGLPlayer)
        {
            return OnlineSettings.UrlParameter("experiment");     // a development build in a browser: ?experiment=<code> skips the menu
        }

        string[] args = System.Environment.GetCommandLineArgs();
        for (int i = 0; i + 1 < args.Length; i++)
        {
            if (args[i] == "-experiment")
            {
                return args[i + 1];
            }
        }

        return null;
    }
}
