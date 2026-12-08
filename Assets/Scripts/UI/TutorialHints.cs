using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;

// Popup hints that appear as a participant does things in a tutorial session. The hints are a text file in StreamingAssets (`SessionConfig.hintsFile`), a list of blocks,
// each starting with a trigger line:
//
//     # a comment line
//     @bout 1                    the trigger and which occurrence (default 1)
//     Title line                 the first line is the title, a last "Press [Enter] to ..." line the prompt, the rest the text ([Key] becomes a key chip)
//     You earned {points} points.
//
//     Press [Enter] to continue
//
// A hint is shown once, as a pause popup (the game holds still until Enter); hints that fire together are queued. Triggers (an unknown one is logged as an error and never fires):
//   bout                the nth harvest that took fruit, when it ends (`{points}` = what it earned)
//   patch_switch        the nth patch leaving, as SelectionBreak counts it (a settled move into another tile that qualifies: a bush harvested, not in the cooldown after a selection, not in the last
//                       seconds); needs a session with selections
//   selection_start     the nth selection (selection break), a quarter second after the bushes of its first set have grown (the hint pauses the set's countdown)
//   selection_end       the nth selection (selection break), as it ends
//                       A hint whose prompt line names [Escape] ("Press [Escape] to pause") ends when the participant pauses: in a browser, when they have clicked back in after the pause; elsewhere, at the key.
//   time_elapsed        `@time_elapsed 20`: the first moment 20 foraging seconds have passed (not during a selection break)
//   time_left           `@time_left 60`: the first moment 60 foraging seconds or fewer are left (not during a selection break); the session clock pulses yellow while the hint is up
// A line `!start_clock` in a block (a session with SessionConfig.clockHeldAtStart): the popup shows the session clock, still held, and dismissing it starts the clock and logs `clock_start`; the time triggers wait for it.
// A line `!objective Harvest a bush` adds an objective to the Objectives column (ObjectivesPanel) when the hint is dismissed, after checking off the open ones when it is shown; `!complete` only checks them off.
// Triggers `patch_done` (the last bush of a patch fully harvested: every bush of the tile spent) and `patch_leave` (the player crosses into another tile after harvesting in the one they left; the selection's patch_switch is not counted in a session with a selection schedule).
// Trigger `wall_touch`: the player comes close to a wall of the boxed-in patch (PatchBoundary; the first time in each patch).
// `!reset_score` (dismissing it sets the foraging score to 0, logged `score_reset`) and `!pulse_clock` (the session clock keeps pulsing yellow from the hint to the end); `{seconds}` is the session's length.
// `!delay 0.5` holds a hint back that long after its trigger. `!reword_objective text` changes the open objective's text (`!reword_objective old => new` only when it is `old`), `!flash_score` pulses the score pill while the popup is up, `!unless id` drops the hint if that hint was already shown. Triggers `ready` (in range of a bush and aiming at it), `partial` (a harvest let go with fruit left) and `bush_done` (a bush fully harvested; `{points}` is the whole bush's). `{rate}` is fruit per second, `{test_points}` the most a selection can pay.
// A block with directives and no text shows no popup (its objective is added at once). The trigger `start` fires when the session's first instruction page is dismissed. Logged: `objective_added` (hint, n, text) and `objective_checked` (hint, count).
// Foraging triggers (`bout`, `patch_switch`) are ignored while a selection break is running. A foraging hint waiting in the queue holds back a selection hint behind it (the queue is in order).
// Each shown and dismissed hint is logged (`hint_shown`, `hint_dismissed`: id `trigger:n`, trigger, n). A resumed session skips the hints already shown (the server's `hints_shown`), and a trigger's
// count carries on from the highest hint of it that was shown.
public class TutorialHints : MonoBehaviour
{
    private const float SelectionHintDelay = 0.25f;      // seconds after the first set's bushes have grown before the selection hint appears (the set's countdown runs meanwhile; the hint then pauses it)

    private class Hint
    {
        public string trigger;
        public int n = 1;
        public string text;
        public bool shown;
        public bool waitsForEscape;        // the prompt asks for [Escape]: the hint ends when the participant pauses, not on Enter
        public string objective;           // a line `!objective text`: showing the hint checks off the open objectives, dismissing it adds this one (ObjectivesPanel)
        public bool completes;             // a line `!complete`: showing the hint checks off the open objectives
        public string reword;              // a line `!reword_objective text` (or `old => new`, only when the open objective is `old`): showing the hint changes the open objective's text (it is not checked off)
        public string rewordFrom;
        public bool resetScore;            // a line `!reset_score`: dismissing the hint sets the foraging score back to 0 (logged `score_reset`)
        public bool pulseClock;            // a line `!pulse_clock`: after the hint the session clock keeps pulsing yellow to the end of the session
        public float delay;                // a line `!delay 0.5`: seconds the hint waits after its trigger before it is shown
        public bool flashScore;            // a line `!flash_score`: the score pill pulses yellow while the hint is up
        public string unless;              // a line `!unless id`: the hint is dropped if the hint with this id (`bush_done:1`) was already shown
        public bool startsClock;           // a line `!start_clock` in the block: the hint shows the session clock (still held) and dismissing it starts the clock (SessionConfig.clockHeldAtStart)

        public string Id => $"{trigger}:{n}";
    }

    private readonly List<Hint> _hints = new List<Hint>();
    private readonly Queue<Hint> _queue = new Queue<Hint>();
    private readonly Dictionary<string, int> _counts = new Dictionary<string, int>();
    private SessionConfig _config;
    private SunController _sun;
    private SessionTimerUI _timer;
    private HarvestUI _harvestUI;
    private HarvestManager _harvest;
    private bool _clockPulseStays;
    private WorldData _world;
    private PlayerController _player;
    private readonly Dictionary<int, int> _tileBushes = new Dictionary<int, int>();                 // the bushes in each tile (patch), from the world
    private readonly Dictionary<int, HashSet<int>> _spentInTile = new Dictionary<int, HashSet<int>>();      // the spent bushes' tree ids per tile (also those a resume restored)
    private readonly HashSet<int> _harvestedTiles = new HashSet<int>();                             // tiles where a bush was harvested since the player last left one: leaving it fires `patch_leave`
    private int _playerTile = -1;
    private readonly Dictionary<int, float> _bushPoints = new Dictionary<int, float>();      // what each bush has paid so far, over all its bouts (`{points}` of a `bush_done` hint)
    private DataLogger _log;
    private InstructionsScreen _screen;
    private ObjectivesPanel _objectives;     // only when a hint has an objective
    private Hint _current;
    private string _placeholder = "";
    private bool _released;                // a hint that waits for Escape: the participant has paused (in a browser it ends when they click back in)

    // True while a hint waits for Escape: QuitHandler leaves the key alone (outside a browser it would end the session).
    public static bool AwaitingEscape { get; private set; }

    // When a hint took Escape: QuitHandler (which runs after this script) leaves the key alone for a moment, so that the press that ended the hint, or its repeat, does not end the session too.
    public static bool EscapeJustTaken => Time.unscaledTime - _escapeTakenAt < 0.75f;
    private static float _escapeTakenAt = float.NegativeInfinity;

    public static TutorialHints Create(SessionConfig config, DataLogger log, SunController sun, SessionTimerUI timer, HarvestUI harvestUI = null, WorldData world = null, PlayerController player = null, HarvestManager harvest = null)
    {
        if (config == null || string.IsNullOrEmpty(config.HintsFile))
        {
            return null;
        }

        if (!StreamingData.Exists(config.HintsFile))
        {
            Debug.LogError($"TutorialHints: hints file not found: {config.HintsFile}; write it (docs/DECISIONS.md, 'The tutorial's hints').");
            return null;
        }

        var go = new GameObject("TutorialHints");
        var hints = go.AddComponent<TutorialHints>();
        hints._config = config;
        hints._log = log;
        hints._sun = sun;
        hints._timer = timer;
        hints._harvestUI = harvestUI;
        hints._world = world;
        hints._player = player;
        hints._harvest = harvest;
        hints.CountPatchBushes();
        hints.Parse(StreamingData.ReadText(config.HintsFile));
        if (hints._hints.Exists(h => h.objective != null || h.completes))
        {
            hints._objectives = ObjectivesPanel.Create(sun);
        }

        hints.SkipShown();
        hints._screen = InstructionsScreen.Create();
        return hints;
    }

    // A resumed session does not show again what it showed: the hints the server logged as shown are marked shown, and the counts of their triggers carry on from them
    // (a `bout 2` hint then waits for the second bout of the session, not of this visit).
    private void SkipShown()
    {
        if (!ResumeInfo.MidSession(GameManager.CurrentSessionIndex) || ResumeInfo.Pending.hints_shown == null)
        {
            return;
        }

        foreach (string id in ResumeInfo.Pending.hints_shown)
        {
            foreach (Hint hint in _hints)
            {
                if (!hint.shown && hint.Id == id && !(hint.startsClock && !ResumeInfo.Pending.clock_started))      // a clock-starting hint that was up when the page was reloaded is shown again
                {
                    hint.shown = true;
                    CompleteObjectives(hint);
                    if (hint.reword != null)
                    {
                        _objectives?.ReplaceOpen(hint.reword, hint.rewordFrom);
                    }

                    AddObjective(hint);
                    _counts[hint.trigger] = Mathf.Max(_counts.TryGetValue(hint.trigger, out int c) ? c : 0, hint.n);
                }
            }
        }
    }

    // The blocks of a hints file, in order. A block with an unknown trigger is reported once as an error and kept (it never fires), so a typo shows in the console.
    private void Parse(string text)
    {
        Hint block = null;
        var body = new List<string>();
        void Close()
        {
            if (block != null)
            {
                block.text = string.Join("\n", body).Trim();
                _hints.Add(block);
            }

            body.Clear();
        }

        foreach (string raw in text.Replace("\r", "").Split('\n'))
        {
            string line = raw.TrimEnd();
            if (line.TrimStart().StartsWith("#"))
            {
                continue;
            }

            if (line.StartsWith("@"))
            {
                Close();
                string[] parts = line.Substring(1).Trim().Split(new[] { ' ', '\t' }, System.StringSplitOptions.RemoveEmptyEntries);
                block = new Hint { trigger = parts.Length > 0 ? parts[0].ToLowerInvariant() : "" };
                if (parts.Length > 1 && int.TryParse(parts[1], out int n))
                {
                    block.n = Mathf.Max(1, n);
                }

                if (System.Array.IndexOf(Triggers, block.trigger) < 0)
                {
                    Debug.LogError($"TutorialHints: unknown trigger '{block.trigger}' in {_config.HintsFile}.");
                }

                continue;
            }

            if (block != null && line.Trim().StartsWith("!objective "))
            {
                block.objective = line.Trim().Substring("!objective ".Length).Trim();
                continue;
            }

            if (block != null && line.Trim().StartsWith("!reword_objective "))
            {
                string spec = line.Trim().Substring("!reword_objective ".Length).Trim();
                int arrow = spec.IndexOf(" => ");
                block.rewordFrom = arrow > 0 ? spec.Substring(0, arrow).Trim() : null;
                block.reword = arrow > 0 ? spec.Substring(arrow + 4).Trim() : spec;
                continue;
            }

            if (block != null && line.Trim().StartsWith("!delay ") && float.TryParse(line.Trim().Substring("!delay ".Length), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out float seconds))
            {
                block.delay = Mathf.Max(0f, seconds);
                continue;
            }

            if (block != null && line.Trim().StartsWith("!unless "))
            {
                block.unless = line.Trim().Substring("!unless ".Length).Trim();
                continue;
            }

            if (block != null && line.Trim() == "!reset_score")
            {
                block.resetScore = true;
                continue;
            }

            if (block != null && line.Trim() == "!pulse_clock")
            {
                block.pulseClock = true;
                continue;
            }

            if (block != null && line.Trim() == "!flash_score")
            {
                block.flashScore = true;
                continue;
            }

            if (block != null && line.Trim() == "!complete")
            {
                block.completes = true;
                continue;
            }

            if (block != null && line.Trim() == "!start_clock")
            {
                block.startsClock = true;
                continue;
            }

            if (block != null)
            {
                body.Add(line);
            }
        }

        Close();
    }

    private static readonly string[] Triggers =
    {
        "start", "ready", "bout", "partial", "partial_timed", "bush_done", "patch_done", "patch_leave", "wall_touch", "patch_switch", "selection_start", "selection_end", "time_left", "time_elapsed",
    };

    private void OnEnable()
    {
        InstructionsPanel.OnDismissed += HandleStart;
        HarvestManager.OnHintChanged += HandleReady;
        Tree.OnSpent += HandleSpent;
        PatchBoundary.OnWallTouched += HandleWallTouched;
        HarvestManager.OnHarvestBoutEnded += HandleBout;
        SelectionBreak.OnSetReady += HandleSetReady;
        SelectionBreak.OnLeaving += HandleLeaving;
        SelectionBreak.OnBreakEnded += HandleBreakEnded;
    }

    private void OnDisable()
    {
        AwaitingEscape = false;
        InstructionsPanel.OnDismissed -= HandleStart;
        HarvestManager.OnHintChanged -= HandleReady;
        Tree.OnSpent -= HandleSpent;
        PatchBoundary.OnWallTouched -= HandleWallTouched;
        HarvestManager.OnHarvestBoutEnded -= HandleBout;
        SelectionBreak.OnSetReady -= HandleSetReady;
        SelectionBreak.OnLeaving -= HandleLeaving;
        SelectionBreak.OnBreakEnded -= HandleBreakEnded;
    }

    private void HandleStart()
    {
        Fire("start");
    }

    private void HandleWallTouched()
    {
        Fire("wall_touch");
    }

    private void CountPatchBushes()
    {
        for (int i = 0; _world != null && _world.HasTiles && i < _world.TreeCount; i++)
        {
            int tile = _world.NearestTile(_world.TreePos[2 * i], _world.TreePos[2 * i + 1]);
            _tileBushes[tile] = (_tileBushes.TryGetValue(tile, out int n) ? n : 0) + 1;
        }
    }

    private int TileOf(Tree tree)
    {
        Vector3 p = tree.transform.position;
        return _world.NearestTile(p.x, p.z);
    }

    private void HandleSpent(Tree tree)
    {
        if (_world == null || !_world.HasTiles || tree == null || SelectionBreak.Active)
        {
            return;
        }

        int tile = TileOf(tree);
        if (!_spentInTile.TryGetValue(tile, out HashSet<int> spent))
        {
            _spentInTile[tile] = spent = new HashSet<int>();
        }

        spent.Add(tree.treeId);
    }

    // The player crossed into another tile: after harvesting in the one they left, that is a patch leaving.
    private void TrackPatchLeaving()
    {
        if (_world == null || !_world.HasTiles || _player == null || SelectionBreak.Active)
        {
            return;
        }

        Vector3 p = _player.transform.position;
        int tile = _world.NearestTile(p.x, p.z);
        if (_playerTile < 0)
        {
            _playerTile = tile;
        }
        else if (tile != _playerTile && _world.DepthIntoTile(p.x, p.z, _playerTile, tile) >= _config.SelectionSettleDepth)
        {
            int left = _playerTile;
            _playerTile = tile;
            if (_harvestedTiles.Remove(left))
            {
                Fire("patch_leave");
            }
        }
    }

    // The player is in range of a bush and aiming at it: ready to harvest.
    private void HandleReady(HarvestHint hint)
    {
        if (hint == HarvestHint.Available && !SelectionBreak.Active)
        {
            Fire("ready");
        }
    }

    // The objectives (a no-op without the panel): the open ones are checked off when a hint that names objectives is shown, the hint's own is added when it is dismissed.
    private void CompleteObjectives(Hint hint)
    {
        if (_objectives != null && (hint.objective != null || hint.completes) && _objectives.Count > 0)
        {
            _objectives.CompleteAll();
            _log?.LogEvent("objective_checked", payload: Json.Obj(("hint", hint.Id), ("count", _objectives.Count)));
        }
    }

    private void AddObjective(Hint hint)
    {
        if (_objectives != null && hint.objective != null)
        {
            string text = hint.objective.Replace("{picks}", _config.SelectionPicks.ToString());          // `{picks}`: the bushes a selection asks the participant to pick
            _objectives.Add(text);
            _log?.LogEvent("objective_added", payload: Json.Obj(("hint", hint.Id), ("n", _objectives.Count), ("text", text)));
        }
    }

    private void HandleBout(HarvestBout bout)
    {
        if (!SelectionBreak.Active && !bout.endedBySession && bout.fruitRewards.Count > 0)
        {
            _placeholder = bout.boutTotal.ToString("0");
            Fire("bout");
            int id = bout.tree != null ? bout.tree.treeId : -1;
            _bushPoints[id] = (_bushPoints.TryGetValue(id, out float before) ? before : 0f) + bout.boutTotal;
            if (_world != null && _world.HasTiles && bout.tree != null)
            {
                _harvestedTiles.Add(TileOf(bout.tree));
            }

            if (bout.exhausted)
            {
                _placeholder = _bushPoints[id].ToString("0");       // the whole bush, over all the bouts it took
                Fire("bush_done");
                if (_world != null && _world.HasTiles && bout.tree != null)
                {
                    int tile = TileOf(bout.tree);
                    if (_spentInTile.TryGetValue(tile, out HashSet<int> spent) && _tileBushes.TryGetValue(tile, out int total) && spent.Count >= total)
                    {
                        Fire("patch_done");                          // the last bush of the patch
                    }
                }
            }
            else if (bout.fruitsRemaining > 0)
            {
                Fire(_sun != null && _sun.Untimed ? "partial" : "partial_timed");          // let go with fruit left on the bush: `partial` while the clock is held, `partial_timed` once it runs (its own count)
            }
        }
    }

    private void HandleLeaving(int number)
    {
        _counts["patch_switch"] = number - 1;          // SelectionBreak's own count (it continues across a resume), so Fire makes it `number`
        Fire("patch_switch");
    }

    private void HandleSetReady(int indexInBreak)
    {
        if (indexInBreak == 0)
        {
            StartCoroutine(FireAfter("selection_start", SelectionHintDelay));
        }
    }

    private System.Collections.IEnumerator FireAfter(string trigger, float seconds)
    {
        yield return new WaitForSeconds(seconds);
        Fire(trigger);
    }

    private void HandleBreakEnded()
    {
        Fire("selection_end");
    }

    // Counts the occurrence and queues the hints of this trigger that were waiting for it.
    private void Fire(string trigger)
    {
        int count = _counts.TryGetValue(trigger, out int c) ? c + 1 : 1;
        _counts[trigger] = count;
        foreach (Hint hint in _hints)
        {
            if (!hint.shown && hint.trigger == trigger && hint.n == count)
            {
                if (hint.delay > 0f)
                {
                    hint.shown = true;                       // claimed: it will be queued when the delay is up
                    StartCoroutine(QueueAfter(hint, hint.delay));
                }
                else
                {
                    Queue(hint);
                }
            }
        }
    }

    private System.Collections.IEnumerator QueueAfter(Hint hint, float seconds)
    {
        yield return new WaitForSeconds(seconds);
        Queue(hint);
    }

    private void Queue(Hint hint)
    {
        hint.shown = true;
        if (hint.unless != null && _hints.Exists(h => h.shown && h != hint && h.Id == hint.unless))
        {
            return;                                               // dropped: what it was for has happened already
        }

        if (string.IsNullOrWhiteSpace(hint.text))
        {
            // a block of directives only (no popup): applied at once, and logged as shown so that a resume restores its objective
            CompleteObjectives(hint);
            AddObjective(hint);
            _log?.LogEvent("hint_shown", payload: Json.Obj(("id", hint.Id), ("trigger", hint.trigger), ("n", hint.n)));
            return;
        }

        float rate = 1f / Mathf.Max(0.01f, _config.FruitHarvestDuration);
        hint.text = hint.text.Replace("{points}", _placeholder).Replace("{rate}", rate.ToString("0.##", System.Globalization.CultureInfo.InvariantCulture))
            .Replace("{test_points}", _config.SelectionTopKPoints.ToString("0"))
            .Replace("{picks}", _config.SelectionPicks.ToString())
            .Replace("{seconds}", Mathf.RoundToInt(_config.SessionDuration).ToString());
        _queue.Enqueue(hint);
    }

    private void Update()
    {
        if (_screen == null)
        {
            return;
        }

        TrackPatchLeaving();

        if (_sun != null && !_sun.Untimed && !SelectionBreak.Active && !_sun.SessionComplete && _sun.SessionTimeRemaining > 0f)
        {
            foreach (Hint hint in _hints)
            {
                if (!hint.shown && hint.trigger == "time_left" && _sun.SessionTimeRemaining <= hint.n)
                {
                    Queue(hint);
                }
                else if (!hint.shown && hint.trigger == "time_elapsed" && _config.SessionDuration - _sun.SessionTimeRemaining >= hint.n)
                {
                    Queue(hint);
                }
            }
        }

        if (_current != null && _current.waitsForEscape)
        {
            WaitForEscape();
            return;
        }

        if (_screen.Visible)
        {
            if (Keyboard.current != null && !PointerLockGuard.InputBlocked && (Keyboard.current.enterKey.wasPressedThisFrame || Keyboard.current.numpadEnterKey.wasPressedThisFrame))
            {
                Dismiss();
            }

            return;
        }

        if (_queue.Count > 0 && (!SelectionBreak.Active || _queue.Peek().trigger.StartsWith("selection")))       // only the selection popups may appear during a selection break
        {
            Show(_queue.Dequeue());
        }
    }

    // A hint that asks for [Escape] (its prompt names it). In a browser the key is the browser's and releases the mouse capture, so the pause (PauseGate.Pointer, the "click to continue" screen) is the
    // sign that it was pressed; the popup then gives way to that screen and ends when the participant has clicked back in. Elsewhere the key itself ends the hint.
    private void WaitForEscape()
    {
        bool browser = Application.platform == RuntimePlatform.WebGLPlayer;
        if (!_released)
        {
            bool pressed = browser ? PauseGate.Pointer : Keyboard.current != null && Keyboard.current.escapeKey.wasPressedThisFrame;
            if (pressed)
            {
                _escapeTakenAt = Time.unscaledTime;
                _released = true;
                _screen.Hide();
            }
        }

        if (_released && (!browser || !PauseGate.Pointer))
        {
            Dismiss();
        }
    }

    private void Show(Hint hint)
    {
        _current = hint;
        string[] lines = hint.text.Trim().Split('\n');
        string title = System.Text.RegularExpressions.Regex.Replace(lines[0], "<[^>]+>", "").Trim().Replace(" // ", "\n");
        int last = lines.Length - 1;
        string prompt = "Press [Enter] to continue";
        if (last > 0 && lines[last].TrimStart().StartsWith("Press"))
        {
            prompt = lines[last].Trim();
            last--;
        }

        string body = string.Join("\n", lines, 1, Mathf.Max(0, last)).Trim();
        _released = false;
        hint.waitsForEscape = prompt.IndexOf("[Escape]", System.StringComparison.OrdinalIgnoreCase) >= 0;
        AwaitingEscape = hint.waitsForEscape;
        _screen.Show(GameManager.PartLabel, title, body, prompt);
        PauseGate.Instructions = true;
        if (hint.startsClock && _sun != null)
        {
            _sun.ClockRevealed = true;                      // the clock appears (still held) for the hint that introduces it
        }

        CompleteObjectives(hint);
        if (hint.reword != null && _objectives != null && _objectives.ReplaceOpen(hint.reword, hint.rewordFrom))
        {
            _log?.LogEvent("objective_reworded", payload: Json.Obj(("hint", hint.Id), ("text", hint.reword)));
        }

        _harvestUI?.SetScorePulse(hint.flashScore);
        _timer?.SetPulse(hint.trigger == "time_left" || hint.startsClock || _clockPulseStays);
        _log?.LogEvent("hint_shown", payload: Json.Obj(("id", hint.Id), ("trigger", hint.trigger), ("n", hint.n)));
    }

    private void Dismiss()
    {
        _log?.LogEvent("hint_dismissed", payload: Json.Obj(("id", _current != null ? _current.Id : ""), ("trigger", _current != null ? _current.trigger : ""), ("n", _current != null ? _current.n : 0)));
        _screen.Hide();
        _timer?.SetPulse(false);
        _harvestUI?.SetScorePulse(false);
        if (_current != null && _current.pulseClock)
        {
            _clockPulseStays = true;
        }

        _timer?.SetPulse(_clockPulseStays);
        if (_current != null && _current.resetScore && _harvest != null)
        {
            float before = _harvest.ResetScore();
            _log?.LogEvent("score_reset", payload: Json.Obj(("hint", _current.Id), ("before", before)));       // the running totals of the fruit after this start from 0: replay, the validator and resume count from here
        }

        if (_current != null && _current.startsClock && _sun != null && _sun.Untimed)
        {
            _sun.StartClock();
            _log?.LogEvent("clock_start", payload: Json.Obj(("hint", _current.Id)));      // the logged clock up to now was held (the untimed start): replay, the validator and the server count it as held time
        }

        if (_current != null)
        {
            AddObjective(_current);
        }

        _current = null;
        AwaitingEscape = false;
        if (_queue.Count > 0)
        {
            Show(_queue.Dequeue());
        }
        else
        {
            PauseGate.Instructions = false;
        }
    }
}
