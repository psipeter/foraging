using System;
using System.Collections;
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.Rendering.Universal;

// A selection break: a selection played in place, inside a foraging session, so the participant stays in the foraging stage (SessionConfig.selection*,
// docs/DECISIONS.md "FOR: selection breaks inside the session"). The pilots' design is dense: at the scheduled times (`selectionTimes` of the session clock, waiting up to
// `selectionMaxWait` for a harvest bout to end) the real bushes fade to grayscale (and cannot be aimed at) and a stage rises in front of the player: a grid of selection bushes (the pilots' fine lattice: 9x9, 81 bushes; the first 5x5 grid had 25)
// on a wall (`selectionStageTilt`; the player's camera never moves), the grid's orientation cycling over the four reversals. The player aims at bushes (stationary, any bush in
// view, a started harvest is finished) and picks the best `selectionPicks` of the 25 in `selectionSeconds`. The session clock is held while a break runs (SunController.ClockHeld) and
// a second countdown shows the selection's own seconds; outcomes are hidden and the selection bushes pay nothing (zero fruit rewards), so the score does not move; the selection is
// scored from the values of the picks (SelectionSets.TopKScore) and the points are added at the end. The older design (an arc of bushes after patch leavings, ordered pairs, `selectionLeavings`)
// is still in this class and in the pool generators; docs/RETIRE_ARC_DESIGN.md lists what would go. The sets come from the session's pool file (scripts/selection.py pool), used in order.
// Created at runtime by GameManager (no scene wiring). Change its timing, blocks and events together with scripts/replay.py, visibility.py and validate_run.py.
public class SelectionBreak : MonoBehaviour
{
    [Serializable]
    private class PoolBush
    {
        public int id;
        public int slot;
        public float shape;
        public float color;
        public float moisture;
        public float value;
    }

    [Serializable]
    private class PoolSet
    {
        public int index;
        public string kind;                   // "grid" (also when absent: every older pool), "choice": two bushes, one click picks the one worth more (docs/PAIR_PICKER_PLAN.md), or "rank": four bushes in a row, ranked best to worst (docs/RANK_PROBES_PLAN.md)
        public int pickCount;                 // picks that end the set; 0 = the pool's
        public PoolBush[] bushes;
    }

    [Serializable]
    private class PoolFile
    {
        public string format;
        public float tieTolerance;
        public int fruitCount;
        public string layout;                 // "grid": the dense design (a lattice of bushes, 81 in the fine plan, `pickCount` of them picked); else an arc
        public int pickCount;
        public float[] vantage;               // x, z of the real-world spot of the choice block's camera (scripts/selection.py choice_vantage: a tile's centre); absent in an older pool
        public float vantageYaw;
        public float[] treePos;
        public float[] canopyRadius;
        public PoolSet[] sets;
    }

    // True from the start of a break to its end: the consumers of HarvestManager's events (HarvestUI, FeedbackAudio, InstructionsPanel) hide outcomes meanwhile.
    public static bool Active { get; private set; }

    // Raised when a selection set has been scored. It carries nothing on purpose: the HUD shows a sealed "+???" and plays a chime, the same whatever the set earned,
    // so the selection teaches nothing about the values.
    public static event System.Action OnSetScored;

    // For the tutorial's hints: a set's bushes have grown (its index in the break), just before its countdown starts; a break ends.
    public static event System.Action<int> OnSetReady;
    public static event System.Action<int> OnLeaving;            // a patch leaving that counts (its number from 1, never reset); the tutorial's patch_switch hints use it
    public static event System.Action OnBreakEnded;

    // The hidden bonus earned in this session's breaks so far (what the correct pairs would pay, also in a practice session); the session's end screen adds it to the points.
    public static float Points { get; private set; }

    // The points the session's selection sets actually paid (0 in a practice session): the session row's ranking_points.
    public static float PaidPoints { get; private set; }

    // True while a choice (the pair picker) is on the stage: the controls bar then lists the choice's keys.
    public static bool ChoiceActive { get; private set; }

    // The most the set just scored could pay, for the sealed "? / n" popup: the grid's top-k points, or a choice block's points for all its choices (the block's popup comes at its end).
    public static float SealedMax { get; private set; }

    // The running set's countdown (seconds), for the clock under the main one.
    public float SecondsLeft { get; private set; }

    private bool Dense => _pool != null && _pool.layout == "grid";
    private static bool IsChoice(PoolSet set) => set != null && (set.kind == "choice" || set.kind == "rank");          // a set seen in the real world from the vantage (a block of them shares one fade): a choice or a rank
    private static bool IsRank(PoolSet set) => set != null && set.kind == "rank";
    private Vector2 Vantage => _pool.vantage != null && _pool.vantage.Length >= 2 ? new Vector2(_pool.vantage[0], _pool.vantage[1]) : Vector2.zero;
    private bool Untimed => _breakNumber <= _config.SelectionUntimedBreaks;          // no time limit and no countdown (SessionConfig.selectionUntimedBreaks)
    private bool TimesMode => _config.SelectionTimes.Length > 0;
    private bool Minigame => _config.SelectionStyle == "minigame";

    private SessionConfig _config;
    private WorldData _world;
    private TreeGenerator _treeGenerator;
    private PlayerController _player;
    private CameraController _camera;
    private HarvestManager _harvest;
    private SunController _sun;
    private HarvestUI _harvestUI;
    private DataLogger _log;
    private SessionTimerUI _timer;
    private PoolFile _pool;
    private TextMeshProUGUI _clockText;
    private GameObject _hud;
    private CanvasGroup _hudGroup;
    private Coroutine _hudFade;

    private bool _running;
    private bool _removingSet;                    // the last set's bushes are still shrinking away
    private bool _ungraying;                      // the world's bushes are still returning to colour
    private Tree[] _real;                         // the world's bushes, grey for the break
    private bool[] _realHarvested;                // whether each was spent (not aimable) before it
    private bool _prepared;

    // The set stands on a disc drawn over the world by a second camera (an unnamed layer: ProjectSettings is not touched).
    public const int StageLayer = 20;
    private GameObject _stageCamera;
    private int _mainCullingMask;
    private SelectionDisc _disc;
    private SelectionStage _stage;                      // the minigame's stage (selectionStyle "minigame"), made at the first break
    private float _stageCentreZ;                       // the stage's middle ahead of the player (the pool's z), set by BuildDisc
    private int _tile = -1;
    private int _switches;                  // qualifying leavings since the last break (the every-N rule)
    private int _leavings;                  // qualifying leavings in the session so far (the scheduled rule, SessionConfig.selectionLeavings)
    private bool _due;                      // a selection is due at the next moment no harvest is under way
    private float _dueAt = -1f;             // session seconds elapsed when the due selection became due (the fixed schedule, SessionConfig.selectionTimes)
    private int _pickTarget;                // picks that end the running set (all its bushes in an arc, `pickCount` in the dense design)
    private TextMeshProUGUI _counterText;   // the dense design's "Picked 2 / 5"
    private int _rerunFrom = -1;            // a break played again after a resume starts at this set (-1: a break begun normally)
    private int _breakNumber;
    private int _poolIndex;
    private int _setCounter;                // sets played in the session so far: the row's position, one after another
    private readonly HashSet<int> _bushesSinceBreak = new HashSet<int>();       // the world's bushes a fruit has been taken from since the last selection ended (since the session began before the first)
    private float _lastEnd = float.NegativeInfinity;       // session seconds elapsed when the last break ended

    // The running set.
    private bool _setLive;
    private float _setClock;
    private float _firstHarvestTime;
    private readonly List<int> _picks = new List<int>();
    private readonly List<float> _pickTimes = new List<float>();
    private readonly Dictionary<int, float> _firstStart = new Dictionary<int, float>();
    private readonly Dictionary<int, Tree> _setTrees = new Dictionary<int, Tree>();
    private int _setSize;
    private bool _checkOverdue;         // a resumed session: selections whose time is long past were skipped while the participant was away (see CatchUp)
    private TextMeshProUGUI _bannerLabel;   // the banner's text: the grid's line, or the choice block's
    private string _bannerGrid, _bannerChoice, _bannerRank;
    private bool _rankSet;                  // ... and it is a rank (four bushes, picks in order, [Enter] confirms) rather than a choice
    private bool _choiceSet;                // the running set is a choice (two bushes, a click commits, no Enter)
    private bool _choiceBlockEnd;           // ... and it is the last choice of its block
    private bool _prevSetChoice;            // the set before was a choice: the screen is still up between choices
    private int _choiceNumber, _choiceTotal; // the running choice's place in its block ("3 / 16")
    private float _breakWorth;             // what the running break's sets have paid so far
    private float _choiceWorth;            // what the running break's choices have paid so far (capped by selectionChoiceMax)
    private float _setLimit;                // seconds the running set allows (selectionSeconds, selectionChoiceSeconds for a choice)
    private bool _confirmed;                // the minigame: [Enter] was pressed with every pick made
    private float _confirmTime = -1f;
    private GameObject _confirmHint;        // the minigame's "Press [Enter] to confirm" line

    // The break component for a session, or null when it has none (no breaks configured, no tiles in the world, no pool file).
    public static SelectionBreak Create(SessionConfig config, WorldData world, TreeGenerator treeGenerator, PlayerController player, CameraController camera,
        HarvestManager harvest, SunController sun, HarvestUI harvestUI, DataLogger log, SessionTimerUI timer)
    {
        Points = 0f;        // statics outlive the scene: a session without breaks must not inherit the last one's
        PaidPoints = 0f;
        if (config == null || (config.SelectionEvery <= 0 && config.SelectionTimes.Length == 0) || world == null || !world.HasTiles)
        {
            return null;
        }

        string path = WorldData.SelectionPoolPathFor(config);
        if (!StreamingData.Exists(path))
        {
            Debug.LogError($"SelectionBreak: pool file not found: {path}; generate it with scripts/selection.py pool {config.name}.");
            return null;
        }

        PoolFile pool = JsonUtility.FromJson<PoolFile>(StreamingData.ReadText(path));
        if (pool == null || pool.format != "ranking-pool" || pool.sets == null || pool.sets.Length == 0)
        {
            Debug.LogError($"SelectionBreak: {path} is not a selection-break pool; regenerate it.");
            return null;
        }

        var go = new GameObject("SelectionBreak");
        var selectionBreak = go.AddComponent<SelectionBreak>();
        selectionBreak._config = config;
        selectionBreak._world = world;
        selectionBreak._treeGenerator = treeGenerator;
        selectionBreak._player = player;
        selectionBreak._camera = camera;
        selectionBreak._harvest = harvest;
        selectionBreak._sun = sun;
        selectionBreak._harvestUI = harvestUI;
        selectionBreak._log = log;
        selectionBreak._timer = timer;
        if (config.SelectionFinal)
        {
            sun.EndHeld = true;                            // the session does not end at the clock's 0 until the final selection has been played
        }
        selectionBreak._pool = pool;
        if (ResumeInfo.MidSession(GameManager.CurrentSessionIndex))
        {
            // What the sets were worth (the end screen shows it) is the correct pairs times the bonus: the paid points are 0 in a practice session, so they would restart the screen at 0.
            // Only the pair count is stored, so in a points mode that weights pairs the practice figure after a resume is this unweighted estimate (the paid points are exact).
            // (In the dense design `ranking_pairs` holds the hits, not pairs, and a score is not a multiple of them: the paid points are all that is known, 0 in a practice session.)
            Points = config.SelectionDesign == "dense" ? ResumeInfo.Pending.ranking_points
                : config.SelectionPointsMode == "pair" ? Mathf.Max(ResumeInfo.Pending.ranking_points, ResumeInfo.Pending.ranking_pairs * config.SelectionBonusPerPair)
                : config.IsPractice ? ResumeInfo.Pending.ranking_pairs * config.SelectionBonusPerPair : ResumeInfo.Pending.ranking_points;
            PaidPoints = ResumeInfo.Pending.ranking_points;
            // Continuing an interrupted session: the numbering, the pool and the rows carry on. The pool continues from the sets that were scored (a set shown but not scored is
            // shown again), and a break the data stopped inside is played again from its first unscored set (the participant's picks in the interrupted set are not kept).
            ResumeReply r = ResumeInfo.Pending;
            selectionBreak._breakNumber = r.breaks;
            selectionBreak._checkOverdue = r.open_break == 0;
            selectionBreak._poolIndex = r.sets_next;
            selectionBreak._setCounter = r.sets_next;
            int[] schedule = config.SelectionLeavings;
            if (r.open_break > 0)
            {
                selectionBreak._breakNumber = r.open_break - 1;                         // RunBreak numbers it again
                selectionBreak._leavings = r.open_break_leaving;
                if (r.open_break_sets_done < config.SetsInBreak(r.open_break))
                {
                    selectionBreak._rerunFrom = r.open_break_sets_done;
                    selectionBreak._due = true;
                }
                else
                {
                    selectionBreak._breakNumber = r.open_break;                         // every set was scored: the break only had its end to come
                }
            }
            else if (r.leavings > 0)
            {
                selectionBreak._leavings = r.leavings;                                   // the schedule continues where it was: a reload does not start the count again
                selectionBreak._due = r.leaving_due;                                     // (a selection that was due and had not begun still comes)
            }
            else if (schedule.Length > 0 && r.breaks > 0)
            {
                selectionBreak._leavings = schedule[Mathf.Min(r.breaks, schedule.Length) - 1];       // a server that does not count the leavings: count on from the last break's number
            }

            // The bushes harvested since the last selection are not restored (the server does not say which they were): after a resume the next selection waits for selectionMinBushes more.
        }

        return selectionBreak;
    }

    private void OnEnable()
    {
        HarvestManager.OnFruitTaken += HandleFruitTaken;
        HarvestManager.OnHarvestBoutStarted += HandleBoutStarted;
    }

    private void OnDisable()
    {
        HarvestManager.OnFruitTaken -= HandleFruitTaken;
        HarvestManager.OnHarvestBoutStarted -= HandleBoutStarted;
    }

    private void OnDestroy()
    {
        TearDownStage();
        if (_stage != null)
        {
            if (SelectionStage.Showing && _sun != null)
            {
                _sun.NoonHeld = false;
                _sun.SetStageLighting(false, Color.clear);
            }

            Destroy(_stage.gameObject);
        }

        if (_harvest != null)
        {
            _harvest.SetSuspended(false);
        }

        Active = false;
        if (_sun != null)
        {
            _sun.ClockHeld = false;
        }

        _timer?.SetPaused(false);

        if (_harvest != null)
        {
            _harvest.SetFruitSeconds(-1f);
        }
    }

    private void Update()
    {
        if (_running)
        {
            RefreshClock();
            return;
        }

        if (_pool == null || Time.timeScale <= 0f || _sun.SessionComplete)
        {
            return;
        }

        if (!_prepared)
        {
            _prepared = true;
            if (!Minigame)
            {
                Tree[] trees = FindObjectsByType<Tree>(FindObjectsSortMode.None);
                if (trees.Length > 0)
                {
                    trees[0].PrepareGray();            // makes the desaturated canopy textures now, not in the first break
                }

                EnsureStageCamera();
            }
        }

        if (_config.SelectionFinal && _sun.EndHeld && _sun.SessionTimeRemaining <= 0f)
        {
            _harvest.CancelBout();                         // the clock ran out: the final selection starts now, just before the end screen
            StartCoroutine(RunBreak());
            return;
        }

        if (TimesMode)
        {
            TickSchedule();
            if (_due && !_harvest.IsHarvesting)
            {
                StartCoroutine(RunBreak());
            }

            return;
        }

        if (_player == null || _world == null)
        {
            return;                // (seen as a NullReferenceException here in the Editor console after playtests of the leaving-based selection, cause not found: the scene was being torn down, or the player was not there yet)
        }

        Vector3 p = _player.transform.position;
        int tile = _world.NearestTile(p.x, p.z);
        if (_tile < 0)
        {
            _tile = tile;
            return;
        }

        // A switch counts once the player is `selectionSettleDepth` past the edge on the new side (0: at the edge, which puts the arc farthest from the next cluster); one inside the cooldown after a break,
        // or in the last seconds of the session, or before enough bushes have been harvested since the last selection, is ignored (it does not wait to fire later, in the middle of the next patch).
        if (tile != _tile && _world.DepthIntoTile(p.x, p.z, _tile, tile) >= _config.SelectionSettleDepth)
        {
            _tile = tile;
            if (SwitchCounts())
            {
                _switches++;
                _leavings++;
                _due = _due || BreakDue();
                OnLeaving?.Invoke(_leavings);
                if (_log != null)
                {
                    _log.LogEvent("rank_leaving", payload: Json.Obj(("n", _leavings), ("tile", tile), ("due", _due)));
                }
            }
        }

        if (_due && !_harvest.IsHarvesting)
        {
            StartCoroutine(RunBreak());
        }
    }

    // The participant was away for `away` seconds (AwayCatchUp), with the session clock at `elapsed` foraging seconds and no selection running: plays the time through and returns how many
    // foraging seconds of it the session clock advances. A selection that falls due in it takes `selectionMissedSeconds` of the away time (the clock is held meanwhile): when all of that
    // had passed the selection was missed entirely and is skipped (its number is in `skipped`, the pool does not move on, nothing is shown); one that was only partly missed is not skipped: it begins
    // when the participant is back. Does not end the session itself: the caller adds the seconds to the clock, which ends it at the duration.
    public float CatchUp(float away, float elapsed, List<int> skipped)
    {
        float duration = _config.SessionDuration;
        float clock = elapsed, wall = away;
        float window = _config.SelectionMissedSeconds;
        float[] times = _config.SelectionTimes;
        while (wall > 0f && clock < duration)
        {
            if (!TimesMode || _breakNumber >= times.Length)
            {
                clock = Mathf.Min(clock + wall, duration);
                break;
            }

            float next = _due ? clock : Mathf.Max(times[_breakNumber], clock);
            if (wall <= next - clock)
            {
                clock += wall;
                break;
            }

            wall -= next - clock;
            clock = next;
            if (wall < window)
            {
                break;                                   // only partly missed: it begins on the participant's return
            }

            _breakNumber++;                              // missed entirely
            skipped.Add(_breakNumber);
            _due = false;
            _dueAt = -1f;
            wall -= window;
        }

        return Mathf.Min(clock, duration) - elapsed;
    }

    // The participant was away for `away` seconds while a selection ran: its countdown uses the time (the set ends at once if it was up). Returns the seconds of the countdown used; the rest
    // of the away time passes in foraging after the break (AwayCatchUp keeps it until the break is over).
    public float FastForward(float away)
    {
        if (!_setLive || Untimed)
        {
            return 0f;                                    // (an untimed set has no countdown to use the time)
        }

        float used = Mathf.Min(away, Mathf.Max(_setLimit - _setClock, 0f));
        _setClock += used;
        SecondsLeft = Mathf.Max(0f, _setLimit - _setClock);
        return used;
    }

    // The log of selections skipped (their numbers): the schedule's `rank_due` as for any selection and `rank_skipped`, no break.
    public void LogSkipped(List<int> numbers)
    {
        float[] times = _config.SelectionTimes;
        foreach (int n in numbers)
        {
            if (_log != null && n >= 1 && n <= times.Length)
            {
                _log.LogEvent("rank_due", payload: Json.Obj(("n", n), ("scheduled", times[n - 1]), ("elapsed", times[n - 1]), ("skipped", true)));
                _log.LogEvent("rank_skipped", payload: Json.Obj(("n", n), ("scheduled", times[n - 1])));
            }
        }
    }

    // The fixed schedule (SessionConfig.selectionTimes): the next selection becomes due when the session's elapsed seconds (the clock is held in a selection) reach its time, and starts at the next moment
    // no harvest bout is under way; a bout that outlasts selectionMaxWait is cancelled. scripts/replay.py and validate_run.py mirror this.
    private void TickSchedule()
    {
        float elapsed = _config.SessionDuration - _sun.SessionTimeRemaining;
        float[] times = _config.SelectionTimes;
        if (_checkOverdue)
        {
            // After a resume: a selection whose time passed more than the wait ago and that was never begun is one the participant's time away skipped (the server counts only the breaks begun).
            _checkOverdue = false;
            var overdue = new List<int>();
            while (_breakNumber < times.Length && !_due && elapsed > times[_breakNumber] + _config.SelectionMaxWait + 1f)
            {
                _breakNumber++;
                overdue.Add(_breakNumber);
            }

            LogSkipped(overdue);
        }

        if (!_due && _breakNumber < times.Length && elapsed >= times[_breakNumber])
        {
            _due = true;
            _dueAt = elapsed;
            if (_log != null)
            {
                _log.LogEvent("rank_due", payload: Json.Obj(("n", _breakNumber + 1), ("scheduled", times[_breakNumber]), ("elapsed", elapsed)));
            }
        }

        if (_due && _dueAt < 0f)
        {
            _dueAt = elapsed;                          // a break played again after a resume
        }

        if (_due && _harvest.IsHarvesting && elapsed - _dueAt >= _config.SelectionMaxWait)
        {
            _harvest.CancelBout();
        }
    }

    // A selection is due at this leaving: it is on the schedule, or, with no schedule, every `selectionEvery`-th since the last break.
    private bool BreakDue()
    {
        int[] schedule = _config.SelectionLeavings;
        return schedule.Length > 0 ? System.Array.IndexOf(schedule, _leavings) >= 0 : _switches >= _config.SelectionEvery;
    }

    private bool SwitchCounts()
    {
        float elapsed = _config.SessionDuration - _sun.SessionTimeRemaining;
        return _sun.SessionTimeRemaining > _config.SelectionLastSeconds && elapsed - _lastEnd >= _config.SelectionCooldown
            && _bushesSinceBreak.Count >= _config.SelectionMinBushes;
    }

    private IEnumerator RunBreak()
    {
        _running = true;
        Active = true;
        _sun.ClockHeld = true;
        _timer?.SetPaused(true);
        _breakNumber++;
        _breakWorth = 0f;
        _choiceWorth = 0f;
        bool again = _rerunFrom >= 0;                    // a break the data stopped inside, played again after a resume
        int firstSet = Mathf.Max(_rerunFrom, 0);
        _rerunFrom = -1;
        _player.SetStationary(true);
        _harvest.SetBlocked(true);
        _harvest.SetAimMode(true, _config.SelectionAimTolerance);
        _harvest.SetFruitSeconds(_config.SelectionFruitSeconds);
        if (_log != null)
        {
            _log.LogEvent("rank_break_start", payload: Json.Obj(("break", _breakNumber), ("switches", _switches), ("tile", _tile), ("pool_index", _poolIndex), ("sets", _config.SetsInBreak(_breakNumber)), ("leaving", _leavings), ("resumed", again)));
        }

        if (Minigame)
        {
            yield return RunMinigame(firstSet);
        }
        else
        {
            // The world's bushes stay where they are but go grey, and none can be aimed at meanwhile.
            _real = FindObjectsByType<Tree>(FindObjectsSortMode.None);
            _realHarvested = new bool[_real.Length];
            for (int i = 0; i < _real.Length; i++)
            {
                _realHarvested[i] = _real[i].isHarvested;
                _real[i].isHarvested = true;
            }

            yield return GrayFade(_real, 0f, 1f);                 // the world's bushes fade to grayscale over the gray-fade seconds, then the stage grows

            for (int s = firstSet; s < _config.SetsInBreak(_breakNumber); s++)
            {
                PoolSet set = _pool.sets[_poolIndex % _pool.sets.Length];
                yield return RunSet(set, s, s == _config.SetsInBreak(_breakNumber) - 1);
                _poolIndex++;
            }

            _player.SetStationary(false);

            while (_removingSet || _ungraying)
            {
                yield return null;
            }

            for (int i = 0; i < _real.Length; i++)
            {
                if (_real[i] != null)
                {
                    _real[i].isHarvested = _realHarvested[i];
                }
            }
        }

        _harvest.RefreshTrees();
        _harvest.SetAimMode(false, 0f);
        _harvest.SetFruitSeconds(-1f);
        _player.SetStationary(false);
        _harvest.SetBlocked(false);
        FadeHud(0f);
        if (_log != null)
        {
            _log.LogEvent("rank_break_end", payload: Json.Obj(("break", _breakNumber)));
        }

        OnBreakEnded?.Invoke();

        Active = false;
        ChoiceActive = false;
        _sun.ClockHeld = false;
        if (_config.SelectionFinal && _sun.SessionTimeRemaining <= 0f)
        {
            _sun.EndHeld = false;                          // that was the final selection: the session is complete and the end screen follows
        }

        _timer?.SetPaused(false);
        _lastEnd = _config.SessionDuration - _sun.SessionTimeRemaining;
        _bushesSinceBreak.Clear();
        _switches = 0;
        _due = false;
        _dueAt = -1f;
        _running = false;
    }

    // The minigame (selectionStyle "minigame"): the screen fades to black, the stage replaces the world's view, each set is played by clicking, the screen fades to black and the world returns.
    // Nothing of the world is touched (it is only not drawn); the player's camera does not turn meanwhile.
    private IEnumerator RunMinigame(int firstSet)
    {
        if (_stage == null)
        {
            _stage = SelectionStage.Create(_config, _camera.PlayerCamera, _harvestUI.GetComponent<Canvas>(), _treeGenerator.Terrain != null ? _treeGenerator.Terrain.MaterialInstance : null);
            _stage.OnPick += HandleStagePick;
            _stage.OnUnpick += HandleStageUnpick;
            _stage.OnConfirm += HandleStageConfirm;
        }

        float black = _config.SelectionBlackSeconds;
        _player.SetFrozen(true);
        _harvest.SetSuspended(true);
        yield return _stage.FadeBlack(1f, black);
        _sun.SetStageLighting(true, _config.SelectionAmbient);
        _stage.Show(true);
        _prevSetChoice = false;
        for (int s = firstSet; s < _config.SetsInBreak(_breakNumber); s++)
        {
            PoolSet set = _pool.sets[_poolIndex % _pool.sets.Length];
            yield return RunStageSet(set, s);
            _poolIndex++;
        }

        _stage.Show(false);
        _sun.NoonHeld = false;
        _sun.SetStageLighting(false, Color.clear);
        _harvest.SetSuspended(false);
        _player.SetFrozen(false);
        yield return null;
        yield return _stage.FadeBlack(0f, black);
    }

    // The choice block's view, under the black cover: the real world seen from the vantage (a camera at the player's eye height, the stage's cursor picks through it), the sun at the solar noon of its path (a
    // moment of the real day, the same at every test), the world's bushes not drawn. The stage's own lighting gives way to the real sun. Undone at the end of the break (RunMinigame).
    private void StartChoiceView()
    {
        Vector2 vantage = Vantage;
        TerrainManager terrain = _treeGenerator.Terrain;
        Vector3 position = new Vector3(vantage.x, terrain.SampleElevation(vantage.x, vantage.y) + _config.SelectionChoiceCameraHeight, vantage.y);
        _sun.SetStageLighting(false, Color.clear);
        _sun.NoonHeld = true;
        _stage.ShowWorld(true, position, _pool.vantageYaw, _config.SelectionChoiceCameraPitch, _config.SelectionChoiceCameraFov, terrain.SampleElevation);
    }

    // One set on the stage: the bushes are built under the black cover, the cover fades, the countdown runs until the picks are made or the seconds are used, the set is scored (hidden) and logged,
    // and the cover returns. The pool's lattice is centred on the stage's origin; the near row is at the bottom of the screen.
    private IEnumerator RunStageSet(PoolSet set, int indexInBreak)
    {
        bool choice = IsChoice(set);
        bool rank = IsRank(set);
        _rankSet = rank;
        bool blockStart = choice && !_prevSetChoice;
        bool blockEnd = choice && !(indexInBreak + 1 < _config.SetsInBreak(_breakNumber) && IsChoice(_pool.sets[(_poolIndex + 1) % _pool.sets.Length]));
        _choiceSet = choice;
        ChoiceActive = choice && !rank;          // (a rank block has [Enter], so it keeps the selection's controls reminder)
        _choiceBlockEnd = blockEnd;
        _setTrees.Clear();
        _setSize = set.bushes.Length;
        int perSet = set.pickCount > 0 ? set.pickCount : _pool.pickCount;
        _pickTarget = Dense ? Mathf.Clamp(perSet > 0 ? perSet : 5, 1, _setSize) : _setSize;
        _setLimit = rank ? _config.SelectionRankSeconds : choice ? _config.SelectionChoiceSeconds : _config.SelectionSeconds;
        if (blockStart)
        {
            _choiceNumber = 0;
            _choiceTotal = 0;
            while (indexInBreak + _choiceTotal < _config.SetsInBreak(_breakNumber) && IsChoice(_pool.sets[(_poolIndex + _choiceTotal) % _pool.sets.Length]))
            {
                _choiceTotal++;
            }
        }

        if (choice)
        {
            _choiceNumber++;
        }

        float minX = float.MaxValue, maxX = float.MinValue, minZ = float.MaxValue, maxZ = float.MinValue;
        foreach (PoolBush b in set.bushes)
        {
            float x = _pool.treePos[2 * b.id], z = _pool.treePos[2 * b.id + 1];
            minX = Mathf.Min(minX, x);
            maxX = Mathf.Max(maxX, x);
            minZ = Mathf.Min(minZ, z);
            maxZ = Mathf.Max(maxZ, z);
        }

        // A choice stands in the real world at the vantage (selectionChoiceVantage, turned by its yaw), where the pool puts it relative to the camera (x to the right, z ahead): no centring on the set, the bushes on the
        // terrain's own height there; a grid is centred on the stage's origin on the stage's ground.
        Vector3 origin = choice ? new Vector3(Vantage.x, 0f, Vantage.y) : SelectionStage.Origin;
        Quaternion turn = Quaternion.Euler(0f, _pool.vantageYaw, 0f);
        var created = new List<Tree>();
        var table = new List<string>();
        foreach (PoolBush b in set.bushes)
        {
            Vector3 relative = choice ? turn * new Vector3(_pool.treePos[2 * b.id], 0f, _pool.treePos[2 * b.id + 1]) : new Vector3(_pool.treePos[2 * b.id] - (minX + maxX) / 2f, 0f, _pool.treePos[2 * b.id + 1] - (minZ + maxZ) / 2f);
            float x = origin.x + relative.x, z = origin.z + relative.z;
            var attributes = new TreeAttributes { shape = b.shape, color = b.color, moisture = b.moisture };
            Tree tree = _treeGenerator.CreateTree(_world.TreeCount + b.id, x, z, attributes, new int[Mathf.Max(_pool.fruitCount, 1)], choice ? float.NaN : origin.y);
            if (tree == null)
            {
                continue;
            }

            TreeGenerator.SetLayerRecursively(tree.gameObject, StageLayer);
            tree.isHarvested = true;               // never harvested; the stage marks it
            _setTrees[b.id] = tree;
            created.Add(tree);
            Vector3 at = tree.transform.position;
            table.Add(Json.Obj(("id", _world.TreeCount + b.id), ("x", (double)at.x), ("z", (double)at.z), ("radius", (double)tree.CanopyRadius), ("shape", (double)b.shape), ("y", (double)at.y)));
        }

        int ground = 0;
        float sunPitch = 0f, sunHeading = 0f;
        if (choice)
        {
            if (blockStart)
            {
                StartChoiceView();
            }
        }
        else
        {
            ground = new System.Random(_config.WorldSeed * 31 + _breakNumber * 7 + indexInBreak).Next(Mathf.Max(_config.TileMoistureLevels, 2));        // the middle tile's ground level, seeded: the same for every participant of a session
            var sunRng = new System.Random(_config.WorldSeed * 31 + _breakNumber * 7 + indexInBreak + 2);
            sunPitch = Mathf.Lerp(_config.SelectionLightPitchRange.x, _config.SelectionLightPitchRange.y, (float)sunRng.NextDouble());
            sunHeading = Mathf.Lerp(_config.SelectionLightHeadingRange.x, _config.SelectionLightHeadingRange.y, (float)sunRng.NextDouble());
            if (_config.SelectionFitStage)
            {
                _stage.FitToBushes(created);                // the fine lattice is wider than the 5x5 the fixed radius and camera were set for
            }

            _stage.SetGround(ground, _config.WorldSeed * 31 + _breakNumber * 7 + indexInBreak + 1);
            _stage.SetLight(sunPitch, sunHeading);              // drawn uniformly from the ranges, seeded: a different sun for each selection, always low enough for long shadows
        }

        _harvest.RefreshTrees();
        if (_log != null)
        {
            if (choice)
            {
                _log.LogEvent("rank_set", payload: Json.Obj(("break", _breakNumber), ("set", set.index), ("fruits", Mathf.Max(_pool.fruitCount, 1)), ("bushes", new Json.Raw("[" + string.Join(",", table) + "]")),
                    ("stage", true), ("minigame", true), ("kind", rank ? "rank" : "choice"), ("world_view", true), ("vantage_x", (double)origin.x), ("vantage_z", (double)origin.z), ("vantage_yaw", _pool.vantageYaw)));
            }
            else
            {
                _log.LogEvent("rank_set", payload: Json.Obj(("break", _breakNumber), ("set", set.index), ("fruits", Mathf.Max(_pool.fruitCount, 1)), ("bushes", new Json.Raw("[" + string.Join(",", table) + "]")),
                    ("stage", true), ("minigame", true), ("ground", ground), ("sun_pitch", sunPitch), ("sun_heading", sunHeading), ("kind", "grid")));
            }
        }

        if (!choice || blockStart)
        {
            ShowHud();
        }
        else
        {
            SecondsLeft = _setLimit;
            UpdateCounter();
        }

        yield return null;
        if (!choice || blockStart)
        {
            yield return _stage.FadeBlack(0f, _config.SelectionBlackSeconds);
        }

        OnSetReady?.Invoke(indexInBreak);
        _picks.Clear();
        _pickTimes.Clear();
        _firstStart.Clear();
        _firstHarvestTime = -1f;
        _setClock = 0f;
        float paused = 0f;
        bool timedOut = false;
        SecondsLeft = _setLimit;
        var ids = new List<string>();
        foreach (PoolBush b in set.bushes)
        {
            ids.Add((_world.TreeCount + b.id).ToString());
        }

        if (_log != null)
        {
            _log.LogEvent("rank_set_start", payload: Json.Obj(("order", indexInBreak), ("set", set.index), ("break", _breakNumber), ("bushes", new Json.Raw("[" + string.Join(",", ids) + "]"))));
            _log.LogEvent("rank_go", payload: Json.Obj(("break", _breakNumber)));
        }

        _setLive = true;
        _confirmed = false;
        _confirmTime = -1f;
        _stage.BeginPicking(created, _pickTarget, choice && !rank, rank);
        while (!_confirmed)
        {
            yield return null;
            if (Time.timeScale <= 0f)
            {
                paused += Time.unscaledDeltaTime;          // held still (mouse released, upload, ...): the set's clock stops
                continue;
            }

            _setClock += Time.deltaTime;
            SecondsLeft = Mathf.Max(0f, _setLimit - _setClock);
            if (!Untimed && _setClock >= _setLimit)
            {
                timedOut = true;
                break;
            }
        }

        _setLive = false;
        _stage.EndPicking();
        FinishSet(set, indexInBreak, timedOut, paused);
        yield return new WaitForSecondsRealtime(choice ? _config.SelectionChoiceHoldSeconds : _config.SelectionBlackSeconds);          // the last pick stays on screen a moment
        if (!choice || blockEnd)
        {
            FadeHud(0f);
            yield return _stage.FadeBlack(1f, _config.SelectionBlackSeconds);
        }

        foreach (Tree tree in created)
        {
            Destroy(tree.gameObject);
        }

        _stage.ClearMarks();
        _setTrees.Clear();
        yield return null;
        _harvest.RefreshTrees();
        if (choice && !blockEnd)
        {
            yield return new WaitForSecondsRealtime(_config.SelectionChoiceGapSeconds);          // bare ground between two choices: no fade, the ground and the light stay
        }

        _prevSetChoice = choice;
    }

    // [Space] on a picked bush takes the pick back (the later picks keep their order); [Enter] with every pick made ends the set.
    private void HandleStageUnpick(Tree tree)
    {
        int index = tree != null ? _picks.IndexOf(tree.treeId) : -1;
        if (!_setLive || index < 0)
        {
            return;
        }

        _picks.RemoveAt(index);
        _pickTimes.RemoveAt(index);
        UpdateCounter();
        if (_log != null)
        {
            _log.LogEvent("rank_unpick", tree.treeId, payload: Json.Obj(("set_time", _setClock), ("break", _breakNumber)));
        }
    }

    private void HandleStageConfirm()
    {
        if (_setLive && _picks.Count == _pickTarget)
        {
            _confirmed = true;
            _confirmTime = _setClock;
            if (_log != null && (!_choiceSet || _rankSet))        // (a choice has no confirm: the click was the pick)
            {
                _log.LogEvent("rank_confirm", payload: Json.Obj(("set_time", _setClock), ("break", _breakNumber)));
            }
        }
    }

    // "Selected n / k", and in the minigame the line that says [Enter] confirms once all k are picked.
    private void UpdateCounter()
    {
        if (_counterText != null)
        {
            _counterText.text = _choiceSet ? $"{_choiceNumber} / {_choiceTotal}" : $"{_picks.Count} / {_pickTarget}";
        }

        if (_confirmHint != null)
        {
            _confirmHint.SetActive(Minigame && (!_choiceSet || _rankSet) && _picks.Count == _pickTarget);
        }
    }

    private void HandleStagePick(Tree tree)
    {
        if (_setLive && tree != null && _setTrees.ContainsValue(tree) && !_picks.Contains(tree.treeId))
        {
            RegisterPick(tree);
        }
    }

    // One set: the bushes grow in front of the player, the countdown runs until the picks are made or the seconds are used, the set is scored (hidden)
    // and logged, and the bushes shrink away. After the break's last set the player is free to move at once; the set's bushes
    // shrink and the real ones regrow around them, and harvesting is allowed again when that is done.
    private IEnumerator RunSet(PoolSet set, int indexInBreak, bool last)
    {
        Vector3 origin = _player.transform.position;
        Quaternion turn = Quaternion.Euler(0f, _camera.Yaw, 0f);
        _setTrees.Clear();
        _setSize = set.bushes.Length;
        _pickTarget = Dense ? Mathf.Clamp(_pool.pickCount > 0 ? _pool.pickCount : 5, 1, _setSize) : _setSize;
        var created = new List<Tree>();
        var scales = new List<Vector3>();
        float discY = _treeGenerator.Terrain.SampleElevation(origin.x, origin.z) - _config.SelectionStageDrop;
        _disc = BuildDisc(set, origin, turn, discY);

        foreach (PoolBush b in set.bushes)
        {
            float lattice = _pool.treePos[2 * b.id + 1] - _stageCentreZ;            // along the slope from the stage's middle
            float local_x = _pool.treePos[2 * b.id], local_z = _stageCentreZ + lattice * Mathf.Cos(_config.SelectionStageTilt * Mathf.Deg2Rad);
            Vector3 offset = turn * new Vector3(local_x, 0f, local_z);
            var attributes = new TreeAttributes { shape = b.shape, color = b.color, moisture = b.moisture };
            float ground = discY + _disc.HeightAt(local_x, lattice);
            Tree tree = _treeGenerator.CreateTree(_world.TreeCount + b.id, origin.x + offset.x, origin.z + offset.z, attributes, new int[Mathf.Max(_pool.fruitCount, 1)], ground);
            if (tree == null)
            {
                continue;
            }

            TreeGenerator.SetLayerRecursively(tree.gameObject, StageLayer);
            tree.transform.rotation = Quaternion.FromToRotation(Vector3.up, _disc.Object.transform.up) * tree.transform.rotation;       // a bush grows out of the stage (upright on a flat one)
            foreach (Renderer stageRenderer in tree.GetComponentsInChildren<Renderer>())
            {
                stageRenderer.receiveShadows = false;          // the real world's shadows must not fall on the stage (a steep stage's near rows lie below the ground and the terrain would shade them)
            }

            tree.isHarvested = true;           // not aimable (no highlight, no ring) until the set has finished growing
            _setTrees[b.id] = tree;
            created.Add(tree);
            scales.Add(tree.transform.localScale);
        }

        foreach (Tree tree in created)
        {
            tree.transform.localScale = tree.transform.localScale * 0.001f;
        }

        _harvest.RefreshTrees();
        if (_log != null)
        {
            // The set's bush table (where the bushes stand, so replay.py and visibility.py can place the bushes): they are not in the world file.
            var table = new List<string>();
            foreach (PoolBush b in set.bushes)
            {
                if (_setTrees.TryGetValue(b.id, out Tree placed))
                {
                    Vector3 at = placed.transform.position;
                    // `y` is the ground height under the bush (on the disc)
                    table.Add(Json.Obj(("id", _world.TreeCount + b.id), ("x", (double)at.x), ("z", (double)at.z), ("radius", (double)placed.CanopyRadius), ("shape", (double)b.shape), ("y", (double)at.y)));
                }
            }

            _log.LogEvent("rank_set", payload: Json.Obj(("break", _breakNumber), ("set", set.index), ("fruits", Mathf.Max(_pool.fruitCount, 1)), ("bushes", new Json.Raw("[" + string.Join(",", table) + "]")),
                ("stage", true), ("disc_texture", _disc.TextureIndex),
                ("up_x", (double)_disc.Object.transform.up.x), ("up_y", (double)_disc.Object.transform.up.y), ("up_z", (double)_disc.Object.transform.up.z)));
        }

        ShowHud();
        yield return Scale(created.ToArray(), scales.ToArray(), 0f, 1f, _disc.Object.transform);
        foreach (Tree tree in created)
        {
            tree.isHarvested = false;
        }

        OnSetReady?.Invoke(indexInBreak);
        _picks.Clear();
        _pickTimes.Clear();
        _firstStart.Clear();
        _firstHarvestTime = -1f;
        _setClock = 0f;
        float paused = 0f;
        bool timedOut = false;
        SecondsLeft = _config.SelectionSeconds;
        var ids = new List<string>();
        foreach (PoolBush b in set.bushes)
        {
            ids.Add((_world.TreeCount + b.id).ToString());
        }

        if (_log != null)
        {
            _log.LogEvent("rank_set_start", payload: Json.Obj(("order", indexInBreak), ("set", set.index), ("break", _breakNumber), ("bushes", new Json.Raw("[" + string.Join(",", ids) + "]"))));
        }

        _setLive = true;
        _harvest.SetBlocked(false);
        if (_log != null)
        {
            _log.LogEvent("rank_go", payload: Json.Obj(("break", _breakNumber)));       // the end of the harvest block: replay ignores presses up to and including this frame
        }

        while (true)
        {
            yield return null;
            if (Time.timeScale <= 0f)
            {
                paused += Time.unscaledDeltaTime;          // held still (mouse released, upload, ...): the set's clock stops
                continue;
            }

            _setClock += Time.deltaTime;
            SecondsLeft = Mathf.Max(0f, _config.SelectionSeconds - _setClock);
            if (_firstHarvestTime < 0f && _harvest.IsHarvesting)
            {
                _firstHarvestTime = _setClock;
            }

            if (_picks.Count == _pickTarget)
            {
                break;
            }

            if (!Untimed && _setClock >= _config.SelectionSeconds)
            {
                _harvest.CancelBout();
                timedOut = true;
                break;
            }
        }

        _setLive = false;
        _harvest.SetBlocked(true);

        foreach (Tree tree in created)
        {
            tree.isHarvested = true;           // no highlight or ring while the set shrinks away
        }

        FinishSet(set, indexInBreak, timedOut, paused);
        if (last)
        {
            if (!Dense)
            {
                _player.SetStationary(false);
            }

            FadeHud(0f);
            _removingSet = true;
            _ungraying = true;
            StartCoroutine(RemoveSet(created, scales, _disc));
            StartCoroutine(GrayFadeBack());
            yield break;
        }

        FadeHud(0f);
        yield return new WaitForSecondsRealtime(_config.SelectionFadeSeconds);
        yield return RemoveSet(created, scales, _disc);
    }

    // The set's bushes shrink away and are destroyed.
    private IEnumerator RemoveSet(List<Tree> created, List<Vector3> scales, SelectionDisc disc)
    {
        yield return Scale(created.ToArray(), scales.ToArray(), 1f, 0f, disc.Object.transform);
        Destroy(disc.Object);

        foreach (Tree tree in created)
        {
            tree.SetRank(0);
            Destroy(tree.gameObject);
        }

        _setTrees.Clear();
        yield return null;
        _harvest.RefreshTrees();
        _removingSet = false;
    }

    private void FinishSet(PoolSet set, int indexInBreak, bool timedOut, float paused)
    {
        var values = new Dictionary<int, float>();
        var setIds = new List<int>();
        foreach (PoolBush b in set.bushes)
        {
            values[_world.TreeCount + b.id] = b.value;
            setIds.Add(_world.TreeCount + b.id);
        }

        int correct, total;
        float worth;
        float score = 0f;
        bool paid = true;
        if (_rankSet)
        {
            // a rank: the four bushes in the order picked; every pair of the six whose values differ by more than the tolerance is correct when both are ranked and the better one first (a set left unfinished at the time limit pays only the pairs ranked); selectionRankPoints a pair (scripts/selection.py selections_to_points is the same rule)
            float tie = _pool.tieTolerance > 0f ? _pool.tieTolerance : 0.05f;
            SelectionSets.ScorePairs(setIds, values, _picks, tie, "pair", out correct, out total, out float weight);
            score = correct * _config.SelectionRankPoints;
            worth = score;
        }
        else if (_choiceSet)
        {
            // a choice: one pick of two bushes, correct when it is the one worth more (ties within the pool's tolerance count either way; scripts/selection.py choice_correct); a miss (timed out) is no pick and pays nothing
            float tie = _pool.tieTolerance > 0f ? _pool.tieTolerance : 0.05f;
            correct = SelectionSets.ChoiceCorrect(_picks, setIds, values, tie) ? 1 : 0;
            total = 1;
            score = correct * _config.SelectionChoicePoints;
            worth = score;
        }
        else if (Dense)
        {
            // the dense design: the best `pickCount` of the 25, scored 0 to selectionTopKPoints (scripts/selection.py top_k_score); every selection pays (selectionPaid "all"; "one" pays the one drawn from the world seed)
            var pickedValues = new List<float>();
            foreach (int id in _picks)
            {
                pickedValues.Add(values[id]);
            }

            score = SelectionSets.TopKScore(pickedValues, new List<float>(values.Values), _pickTarget, _config.SelectionTopKPoints);
            correct = SelectionSets.TopKHits(_picks, values, _pickTarget);
            total = _pickTarget;
            paid = _config.SelectionPaid == "all" || set.index == SelectionSets.PaidSetIndex(_config.WorldSeed, _pool.sets.Length);
            worth = paid ? score : 0f;
        }
        else
        {
            float tie = _pool.tieTolerance > 0f ? _pool.tieTolerance : 0.05f;
            SelectionSets.ScorePairs(setIds, values, _picks, tie, _config.SelectionPointsMode, out correct, out total, out float weight);
            worth = weight * _config.SelectionBonusPerPair;
        }

        if (_choiceSet)
        {
            if (_config.SelectionChoiceMax > 0f)
            {
                worth = Mathf.Min(worth, Mathf.Max(_config.SelectionChoiceMax - _choiceWorth, 0f));        // the break's choices pay at most selectionChoiceMax together
            }

            _choiceWorth += worth;
        }

        _breakWorth += worth;
        float points = _config.IsPractice ? 0f : worth;
        if (!_config.SelectionScoreFinalOnly)
        {
            Points += worth;
            PaidPoints += points;
        }
        else if (_config.SelectionFinal && _sun.SessionTimeRemaining <= 0f)
        {
            Points = _breakWorth;                          // the session's selection score is the final break's alone (the earlier sets' own scores are logged as usual)
            PaidPoints = _config.IsPractice ? 0f : _breakWorth;
        }
        if (!_choiceSet || _choiceBlockEnd)
        {
            float blockMax = _rankSet ? _config.SelectionRankPoints * 6f * _choiceTotal : _config.SelectionChoicePoints * _choiceTotal;
            SealedMax = _choiceSet ? (_config.SelectionChoiceMax > 0f ? _config.SelectionChoiceMax : blockMax) : _config.SelectionTopKPoints;
            OnSetScored?.Invoke();                         // a choice block seals one "+???" at its end, not one per choice
        }

        if (_log == null)
        {
            return;
        }

        var times = new List<string>();
        foreach (float t in _pickTimes)
        {
            times.Add(SelectionSets.F(t));
        }

        _log.LogEvent("rank_set_end", payload: Json.Obj(("picked", new Json.Raw("[" + string.Join(",", _picks) + "]")), ("pick_times", new Json.Raw("[" + string.Join(",", times) + "]")),
            ("correct_pairs", correct), ("total_pairs", total), ("first_harvest_time", _firstHarvestTime < 0f ? null : (object)_firstHarvestTime), ("timed_out", timedOut ? 1 : 0),
            ("paused_seconds", paused), ("points", points), ("break", _breakNumber), ("score", Dense ? (object)score : null), ("paid", Dense ? (object)(paid ? 1 : 0) : null),
            ("confirm_time", Minigame && !timedOut ? (object)_confirmTime : null)));

        var objects = new List<string>();
        foreach (PoolBush b in set.bushes)
        {
            int id = _world.TreeCount + b.id;
            int index = _picks.IndexOf(id);
            _setTrees.TryGetValue(b.id, out Tree tree);
            objects.Add(SelectionSets.BushObject(id, b.slot, b.shape, b.color, b.moisture, b.value, index + 1, _firstStart.TryGetValue(id, out float started) ? started : -1f,
                index >= 0 ? _pickTimes[index] : -1f, tree != null ? tree.FruitCount - tree.FruitsRemaining : 0));
        }

        float response = timedOut ? _setLimit : (Minigame ? _confirmTime : (_pickTimes.Count > 0 ? _pickTimes[_pickTimes.Count - 1] : 0f));
        Vector3 p = _player.transform.position;
        _log.LogSet(SelectionSets.RowCells(_setCounter++, set.index, p.x, p.z, timedOut, response, _firstHarvestTime, points, paused, _setSize, correct, total, objects));
    }

    private void HandleBoutStarted(Tree tree)
    {
        if (_setLive && tree != null && _setTrees.ContainsValue(tree) && !_firstStart.ContainsKey(tree.treeId))
        {
            _firstStart[tree.treeId] = _setClock;
        }
    }

    // A fruit of a set's bush; the bush finished (every fruit taken) takes the next rank, which is shown above it.
    private void HandleFruitTaken(Tree tree)
    {
        if (!_running && tree != null && tree.treeId < _world.TreeCount)
        {
            _bushesSinceBreak.Add(tree.treeId);
        }

        if (!_setLive || tree == null || !_setTrees.ContainsValue(tree) || _picks.Contains(tree.treeId) || tree.FruitsRemaining > 0)
        {
            return;
        }

        RegisterPick(tree);
    }

    // A pick (a bush whose harvest finished, or a click in the minigame) is the next one: its rank, its time, the counter and the log.
    private void RegisterPick(Tree tree)
    {
        _picks.Add(tree.treeId);
        _pickTimes.Add(_setClock);
        if (!Dense)
        {
            tree.SetRank(_picks.Count);                   // (the dense design marks nothing above a picked bush: the HUD counts the picks)
        }

        UpdateCounter();
        if (_log != null)
        {
            _log.LogEvent("rank_pick", tree.treeId, payload: Json.Obj(("rank", _picks.Count), ("set_time", _setClock), ("break", _breakNumber)));
        }
    }

    private IEnumerator GrayFadeBack()
    {
        yield return GrayFade(_real, 1f, 0f);
        _ungraying = false;
    }

    private IEnumerator GrayFade(Tree[] trees, float from, float to)
    {
        float seconds = Mathf.Max(_config.SelectionGraySeconds, 0.01f);
        float elapsed = 0f;
        while (elapsed < seconds)
        {
            elapsed += Time.deltaTime;
            float amount = Mathf.Lerp(from, to, Mathf.Clamp01(elapsed / seconds));
            foreach (Tree tree in trees)
            {
                if (tree != null)
                {
                    tree.SetGray(amount);
                }
            }

            GrayTerrain(amount);

            yield return null;
        }

        foreach (Tree tree in trees)
        {
            if (tree != null)
            {
                tree.SetGray(to);
            }
        }

        GrayTerrain(to);
    }

    // A disc of terrain just bigger than the set's bushes, in the set's frame (the player at the origin, z ahead).
    private SelectionDisc BuildDisc(PoolSet set, Vector3 origin, Quaternion turn, float discY)
    {
        float minX = float.MaxValue, maxX = float.MinValue, minLattice = float.MaxValue, maxLattice = float.MinValue;
        foreach (PoolBush b in set.bushes)
        {
            float x = _pool.treePos[2 * b.id], lattice = _pool.treePos[2 * b.id + 1], r = _pool.canopyRadius[b.id];
            minX = Mathf.Min(minX, x - r);
            maxX = Mathf.Max(maxX, x + r);
            minLattice = Mathf.Min(minLattice, lattice - r);
            maxLattice = Mathf.Max(maxLattice, lattice + r);
        }

        // The pool's lattice is laid along the stage's slope (rows `gridSpacing` apart on the stage): the stage's middle stays where the pool put it (`_stageCentreZ`, ahead of the player), a row's
        // distance from it along the slope is `lattice`, and its place is `lattice * cos(tilt)` further ahead and `lattice * sin(tilt)` higher (a stage tipped to 90 degrees is a wall in front of
        // the player). With no tilt this is the pool's own z. The logged x, z and y of each bush are the result, which replay and visibility read.
        _stageCentreZ = (minLattice + maxLattice) / 2f;
        var centre = new Vector2((minX + maxX) / 2f, _stageCentreZ);
        float margin = _config.SelectionStageMargin;
        Vector3 position = origin + turn * new Vector3(centre.x, 0f, centre.y);
        position.y = discY;
        int seed = _config.WorldSeed * 31 + _breakNumber;
        return SelectionDisc.Create(_treeGenerator.Terrain.MaterialInstance, position, turn, centre, (maxX - minX) / 2f + margin, (maxLattice - minLattice) / 2f + margin, _config.WorldHalfExtent, seed, StageLayer, _config.SelectionStageTilt);
    }

    // A second (overlay) camera draws the stage layer over the world after clearing depth, so the real terrain cannot hide the disc below it; the main camera never
    // draws that layer. The camera is made once, in the session's first frames, and stays in the stack: adding it for a break and removing it afterwards made the browser show a black
    // frame or two when a selection ended (the logs show no hitch and no pause overlay then), and a stack that never changes cannot.
    private void EnsureStageCamera()
    {
        Camera main = _camera != null ? _camera.PlayerCamera : null;
        if (main == null || _stageCamera != null)
        {
            return;
        }

        _mainCullingMask = main.cullingMask;
        main.cullingMask &= ~(1 << StageLayer);
        _stageCamera = new GameObject("SelectionStageCamera");
        _stageCamera.transform.SetParent(main.transform, false);
        Camera overlay = _stageCamera.AddComponent<Camera>();
        overlay.CopyFrom(main);
        overlay.cullingMask = 1 << StageLayer;
        overlay.clearFlags = CameraClearFlags.Depth;
        overlay.depth = main.depth + 1f;
        var data = _stageCamera.AddComponent<UniversalAdditionalCameraData>();
        data.renderType = CameraRenderType.Overlay;
        main.GetUniversalAdditionalCameraData().cameraStack.Add(overlay);
    }

    private void TearDownStage()
    {
        if (_stageCamera == null)
        {
            return;
        }

        Camera main = _camera != null ? _camera.PlayerCamera : null;
        if (main != null)
        {
            main.cullingMask = _mainCullingMask;
            main.GetUniversalAdditionalCameraData().cameraStack.Remove(_stageCamera.GetComponent<Camera>());
        }

        Destroy(_stageCamera);
        _stageCamera = null;
    }

    // The terrain behind the stage fades part of the way to grey with the world's bushes (the amount is selectionStageWorldGray).
    private void GrayTerrain(float amount)
    {
        if (_treeGenerator != null && _treeGenerator.Terrain != null)
        {
            _treeGenerator.Terrain.SetGray(amount * _config.SelectionStageWorldGray);
        }
    }

    // The trees' scales move from `from` to `to` times their own over the fade (not exactly zero: a zero-scale collider logs warnings).
    private IEnumerator Scale(Tree[] trees, Vector3[] full, float from, float to, Transform disc)
    {
        float seconds = Mathf.Max(_config.SelectionFadeSeconds, 0.01f);
        float elapsed = 0f;
        while (elapsed < seconds)
        {
            elapsed += Time.deltaTime;
            float t = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(elapsed / seconds));
            float factor = Mathf.Max(Mathf.Lerp(from, to, t), 0.001f);
            disc.localScale = Vector3.one * factor;

            for (int i = 0; i < trees.Length; i++)
            {
                if (trees[i] != null)
                {
                    trees[i].transform.localScale = full[i] * factor;
                }
            }

            yield return null;
        }

        disc.localScale = Vector3.one * Mathf.Max(to, 0.001f);

        for (int i = 0; i < trees.Length; i++)
        {
            if (trees[i] != null)
            {
                trees[i].transform.localScale = full[i] * Mathf.Max(to, 0.001f);
            }
        }
    }

    private void RefreshClock()
    {
        if (_clockText != null)
        {
            int whole = Mathf.CeilToInt(SecondsLeft);
            _clockText.text = $"{whole / 60:D2}:{whole % 60:D2}";
        }
    }

    // The line at the top of the screen, the countdown under the main clock appear with a set's bushes: the countdown
    // is set to the set's full seconds first, so it never shows 00:00 or the last set's value, and everything fades in over the bushes' growth.
    private void ShowHud()
    {
        Canvas canvas = _harvestUI != null ? _harvestUI.GetComponent<Canvas>() : null;
        if (canvas == null)
        {
            return;
        }

        if (_hud == null)
        {
            _hud = new GameObject("SelectionBreakHud", typeof(RectTransform), typeof(CanvasGroup));
            _hud.transform.SetParent(canvas.transform, false);
            _hudGroup = _hud.GetComponent<CanvasGroup>();
            _hudGroup.blocksRaycasts = false;
            _hudGroup.interactable = false;
            var rect = _hud.GetComponent<RectTransform>();
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
            Color plate = new Color(0.06f, 0.067f, 0.09f, 0.55f);
            if (!string.IsNullOrEmpty(_config.SelectionText))          // (an empty selectionText: no banner, the tutorial's objective says it)
            {
                string bannerText = UiStyle.Chips(_config.SelectionText.Replace("{picks}", _pickTarget.ToString()));          // `{picks}`: the bushes to pick          // [Key] in the text is a key chip
                TextMeshProUGUI banner = UiStyle.Label(_hud.transform, "Banner", bannerText, 32f, TextAlignmentOptions.Center, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), Color.white);
                banner.font = UiStyle.BoldFont != null ? UiStyle.BoldFont : banner.font;
                string choiceText = string.IsNullOrEmpty(_config.SelectionChoiceText) ? bannerText : UiStyle.Chips(_config.SelectionChoiceText);
                string rankText = string.IsNullOrEmpty(_config.SelectionRankText) ? choiceText : UiStyle.Chips(_config.SelectionRankText);
                float bannerWidth = Mathf.Clamp(Mathf.Max(banner.GetPreferredValues(bannerText, 4000f, 0f).x, banner.GetPreferredValues(choiceText, 4000f, 0f).x, banner.GetPreferredValues(rankText, 4000f, 0f).x) + 100f, 560f, 1700f);          // the plate is as wide as its longer line
                UiStyle.HudPlate(banner, new Vector2(0f, -64f), new Vector2(bannerWidth, 64f), 32f, plate, "BannerPlate");
                _bannerLabel = banner;
                _bannerGrid = bannerText;
                _bannerChoice = choiceText;
                _bannerRank = rankText;
            }

            _counterText = Dense ? UiStyle.Label(_hud.transform, "Counter", "", 46f, TextAlignmentOptions.Center, new Vector2(1f, 1f), new Vector2(1f, 1f), Color.white) : null;
            if (_counterText != null)
            {
                UiStyle.HudPlate(_counterText, new Vector2(-(64f + 130f), -(44f + 34f + 76f)), new Vector2(260f, 68f), 46f, plate, "CounterPlate");        // the score pill's size
            }

            if (Minigame)
            {
                HintPill confirm = HintPill.Create(_hud.transform, "ConfirmHint", 140f);
                confirm.Show("Press [Enter] to confirm");
                _confirmHint = confirm.gameObject;
                _confirmHint.SetActive(false);
            }

            _clockText = UiStyle.Label(_hud.transform, "Countdown", "", 46f, TextAlignmentOptions.Center, new Vector2(0f, 1f), new Vector2(0f, 1f), Color.white);
            UiStyle.HudPlate(_clockText, new Vector2(64f + 110f, -(44f + 34f + 76f)), new Vector2(220f, 68f), 46f, plate, "CountdownPlate");
        }

        SecondsLeft = _setLimit > 0f ? _setLimit : _config.SelectionSeconds;
        if (_bannerLabel != null)
        {
            _bannerLabel.text = _rankSet ? _bannerRank : _choiceSet ? _bannerChoice : _bannerGrid;
        }

        UpdateCounter();

        bool timed = !Untimed;                              // the countdown and its plate are not shown in an untimed selection
        _clockText.gameObject.SetActive(timed);
        Transform countdownPlate = _clockText.transform.parent != null ? _clockText.transform.parent.Find("CountdownPlate") : null;
        if (countdownPlate != null)
        {
            countdownPlate.gameObject.SetActive(timed);
        }

        RefreshClock();
        _hudGroup.alpha = 0f;
        _hud.SetActive(true);
        FadeHud(1f);
    }

    // Fades the line and the countdown to `target` (1 in, 0 out) over the fade seconds, alongside the bushes' growth or shrinking.
    private void FadeHud(float target)
    {
        if (_hud == null)
        {
            return;
        }

        if (_hudFade != null)
        {
            StopCoroutine(_hudFade);
        }

        _hudFade = StartCoroutine(FadeHudRoutine(target));
    }

    private IEnumerator FadeHudRoutine(float target)
    {
        float from = _hudGroup.alpha;
        float seconds = Mathf.Max(_config.SelectionFadeSeconds, 0.01f);
        float elapsed = 0f;
        while (elapsed < seconds)
        {
            elapsed += Time.deltaTime;
            _hudGroup.alpha = Mathf.Lerp(from, target, Mathf.Clamp01(elapsed / seconds));
            yield return null;
        }

        _hudGroup.alpha = target;
        if (target <= 0f)
        {
            _hud.SetActive(false);
        }

        _hudFade = null;
    }

}
