using System.Collections;
using System.IO;
using UnityEngine;
using UnityEngine.InputSystem;

public class InstructionsPanel : MonoBehaviour
{
    private const string FallbackInstructions =
        "Foraging task\n\n" +
        "Harvest bushes to collect **points**\n" +
        "Walk next to a bush and hold [Space] to harvest\n\n" +
        "Press [Enter] to begin";

    public SessionConfig sessionConfig;
    public DataLogger dataLogger;           // set by GameManager: the screens shown are logged (`instructions_shown` / `instructions_dismissed`)

    private InstructionsScreen _screen;
    private HintPill _reminder;
    private bool _reminderForSelection;

    public static event System.Action OnDismissed;          // the session's instruction page was dismissed (TutorialHints' `start` trigger)

    private const int ReminderSortingOrder = 50;             // above the HUD, below every popup
    private const float FirstScreenDelay = 1f;          // seconds the world is shown, the game held, before a session's instruction screen appears

    private IEnumerator Start()
    {
        bool resumed = ResumeInfo.MidSession(GameManager.CurrentSessionIndex);        // decided now: the resume state is cleared a couple of frames into the scene
        _screen = InstructionsScreen.Create();
        PauseGate.Instructions = true;
        CreateControlsReminder();
        if (!resumed)
        {
            yield return new WaitForSecondsRealtime(FirstScreenDelay);          // a resumed session is covered until its pose is back (DataLogger), so its page comes at once
        }

        ShowText(LoadInstructions(resumed), GameManager.PartLabel);
        dataLogger?.LogEvent("instructions_shown", payload: Json.Obj(("kind", resumed ? "welcome_back" : "instructions"), ("file", resumed ? "instructions_resume.txt" : (sessionConfig != null ? sessionConfig.InstructionsFile : ""))));
    }

    // The file's first line is the central instruction (the title), the last "Press [Key] to ..." line the prompt, the rest the text; `eyebrow` is the small line above it
    // ("Session n of m", "Tutorial"), and [Key] in the text becomes a key chip. " // " in the title is a line break.
    private void ShowText(string text, string eyebrow)
    {
        string[] lines = text.Replace("\r", "").Trim().Split('\n');
        string title = System.Text.RegularExpressions.Regex.Replace(lines[0], "<[^>]+>", "").Trim().Replace(" // ", "\n");      // " // " is a line break in the title, to choose where it wraps
        int last = lines.Length - 1;
        string prompt = "Press [Enter] to begin";
        if (last > 0 && lines[last].TrimStart().StartsWith("Press"))
        {
            prompt = lines[last].Trim();
            last--;
        }

        string body = string.Join("\n", lines, 1, Mathf.Max(0, last)).Trim();
        _screen.Show(eyebrow, title, body, prompt);
    }

    private string LoadInstructions(bool resumed)
    {
        string file = sessionConfig != null ? sessionConfig.InstructionsFile : "instructions.txt";
        if (resumed)
        {
            file = "instructions_resume.txt";       // the participant is coming back to an interrupted session
        }
        string text = FallbackInstructions;
        try
        {
            if (StreamingData.Exists(file))
            {
                text = StreamingData.ReadText(file);
            }
        }
        catch (IOException)
        {
            text = FallbackInstructions;
        }

        return text
            .Replace("{part}", GameManager.SessionNumber.ToString())
            .Replace("{total}", GameManager.SessionCount.ToString());
    }

    // The controls hint kept on screen for the whole session (sessions that set one in their config), on a pill at the bottom: "[Mouse] look  [W / S] walk ...".
    private void CreateControlsReminder()
    {
        if (sessionConfig == null || string.IsNullOrEmpty(sessionConfig.ControlsReminder))
        {
            return;
        }

        Transform canvas = UiStyle.Canvas("ControlsReminder", null, ReminderSortingOrder).transform;
        _reminder = HintPill.Create(canvas, "ControlsReminder", 44f, 0.5f);
        if (sessionConfig.ControlsToggle)
        {
            // the main sessions: a small pill at the lower left, the full bar by key and for the first seconds of the session and of each selection
            _collapsed = HintPill.Create(canvas, "ControlsCollapsed", 44f, 0.5f).AtLowerLeft(44f);
            _controlsOpen = true;
            SetAutoShow(true, "auto");
            RefreshControlsPill();
            return;
        }

        _reminder.Show(FormatControls(sessionConfig.ControlsReminder, sessionConfig.AllowPause));
    }

    private HintPill _collapsed;
    private bool _controlsOpen, _autoShowing, _wasSelection, _wasChoice;
    private static bool _selectionBarDismissed;          // static: it outlives the scene reload between sessions (a participant who hid the selection bar keeps it hidden)
    private float _autoShowLeft;

    // The text of the full bar for the phase (foraging or selection), with the key that hides it as its last item.
    private string FullControlsText()
    {
        string phase = SelectionBreak.Active && !string.IsNullOrEmpty(sessionConfig.ControlsReminderSelection) ? SelectionReminder() : sessionConfig.ControlsReminder;
        return FormatControls(phase + ". C: hide controls", sessionConfig.AllowPause);
    }

    // The selection's controls: a choice block (the pair picker) has its own (no Enter), when the session gives one.
    private string SelectionReminder()
    {
        return SelectionBreak.ChoiceActive && !string.IsNullOrEmpty(sessionConfig.ControlsReminderChoice) ? sessionConfig.ControlsReminderChoice : sessionConfig.ControlsReminderSelection;
    }

    private void RefreshControlsPill()
    {
        if (_controlsOpen)
        {
            _collapsed.Hide();
            _reminder.Show(FullControlsText());
        }
        else
        {
            _reminder.Hide();
            _collapsed.Show(FormatControls("C: controls", true));
        }
    }

    private void SetAutoShow(bool on, string source)
    {
        _autoShowing = on;
        _autoShowLeft = on ? sessionConfig.ControlsAutoShowSeconds : 0f;
        if (on)
        {
            _controlsOpen = true;
            dataLogger?.LogEvent("controls_shown", payload: Json.Obj(("source", source), ("selection", SelectionBreak.Active)));
        }
    }

    // The main sessions' controls pill (controlsToggle): the key flips it; the full bar shows by itself for a few seconds of play at the start of the session and of each selection (hidden again when a selection ends).
    private void TickControlsPill()
    {
        if (_collapsed == null)
        {
            return;
        }

        bool changed = false;
        if (SelectionBreak.Active != _wasSelection)
        {
            // every selection opens with the full bar for a few seconds; back in foraging the bar is hidden (it was shown at the start of the session)
            _wasSelection = SelectionBreak.Active;
            if (_wasSelection)
            {
                if (!_selectionBarDismissed && GameManager.CurrentSessionIndex == 0)          // shown at the selections of the first session only (PI, 2026-12-07); a participant who hid it earlier does not get it again
                {
                    SetAutoShow(true, "auto");
                }
            }
            else if (_controlsOpen)
            {
                _autoShowing = false;
                _controlsOpen = false;
                dataLogger?.LogEvent("controls_hidden", payload: Json.Obj(("source", "auto"), ("selection", false)));
            }

            changed = true;
        }

        if (_autoShowing && Time.timeScale > 0f)
        {
            _autoShowLeft -= Time.deltaTime;
            if (_autoShowLeft <= 0f)
            {
                _autoShowing = false;
                _controlsOpen = false;
                dataLogger?.LogEvent("controls_hidden", payload: Json.Obj(("source", "auto"), ("selection", SelectionBreak.Active)));
                changed = true;
            }
        }

        if (Keyboard.current != null && Keyboard.current.cKey.wasPressedThisFrame && Time.timeScale > 0f && !PointerLockGuard.InputBlocked)
        {
            _autoShowing = false;
            _controlsOpen = !_controlsOpen;
            if (SelectionBreak.Active && !_controlsOpen)
            {
                _selectionBarDismissed = true;
            }

            dataLogger?.LogEvent(_controlsOpen ? "controls_shown" : "controls_hidden", payload: Json.Obj(("source", "key"), ("selection", SelectionBreak.Active)));
            changed = true;
        }

        if (SelectionBreak.ChoiceActive != _wasChoice)
        {
            _wasChoice = SelectionBreak.ChoiceActive;
            changed = true;
        }

        if (changed || SelectionBreak.Active != _reminderForSelection)
        {
            _reminderForSelection = SelectionBreak.Active;
            RefreshControlsPill();
        }
    }

    // During a selection the reminder lists the selection's controls (SessionConfig.controlsReminderSelection, when the session sets one) and goes back to the foraging controls after.
    private void ShowReminderForPhase()
    {
        if (_reminder == null || _collapsed != null || string.IsNullOrEmpty(sessionConfig.ControlsReminderSelection) || (SelectionBreak.Active == _reminderForSelection && SelectionBreak.ChoiceActive == _wasChoice))
        {
            return;
        }

        _reminderForSelection = SelectionBreak.Active;
        _wasChoice = SelectionBreak.ChoiceActive;
        _reminder.Show(FormatControls(_reminderForSelection ? SelectionReminder() : sessionConfig.ControlsReminder, sessionConfig.AllowPause));
    }

    // "Mouse: look. W / S: walk." -> "[Mouse] look      [W / S] walk": each "Key: action" pair with the key as a chip, pairs spaced apart.
    private static string FormatControls(string reminder, bool allowPause)
    {
        var pairs = new System.Collections.Generic.List<string>();
        foreach (string part in reminder.Split(new[] { '.' }, System.StringSplitOptions.RemoveEmptyEntries))
        {
            int colon = part.IndexOf(':');
            if (!allowPause && colon > 0 && part.Substring(0, colon).Trim() == "Escape")
            {
                continue;                          // no pause is offered
            }

            string key = colon < 0 ? "" : part.Substring(0, colon).Trim();
            string keys = key == "Mouse / Arrows" ? "[Mouse] or [Arrows]" : $"[{key}]";          // the look controls: a mouse chip and the arrow-key glyph
            pairs.Add(colon < 0 ? part.Trim() : $"{keys} {part.Substring(colon + 1).Trim()}");
        }

        return string.Join("      ", pairs);
    }

    private void Update()
    {
        if (sessionConfig != null)
        {
            ShowReminderForPhase();
            TickControlsPill();
        }

        if (_screen == null || !_screen.Visible || Keyboard.current == null || PointerLockGuard.InputBlocked)   // not while the "Paused" screen covers it
        {
            return;
        }

        // Space is reserved for harvesting, so screens advance with Enter only.
        if (Keyboard.current.enterKey.wasPressedThisFrame ||
            Keyboard.current.numpadEnterKey.wasPressedThisFrame)
        {
            _screen.Hide();
            PauseGate.Instructions = false;
            dataLogger?.LogEvent("instructions_dismissed");
            OnDismissed?.Invoke();
        }
    }
}
