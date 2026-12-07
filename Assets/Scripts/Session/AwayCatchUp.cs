using System;
using System.Collections.Generic;
using UnityEngine;

// With SessionConfig.allowPause off the game never pauses for the participant (docs/DECISIONS.md "No pause offered"). A hidden or backgrounded browser tab, or another window with the focus,
// stops the game's frames, though, so the time the participant was away is played through here, on their return. The away time is measured two ways: from the focus (the wall-clock seconds
// between losing and regaining the window's focus, less the game time that passed meanwhile: none when the browser stops the frames), and, for a browser that stops the frames without a focus
// event, as a gap of more than `awayThresholdSeconds` between frames while the game was running. It is applied when the mouse is back (the click that returns it, PointerLockGuard), or at once if the
// mouse was never lost: the session clock (and so the sun and the selection schedule) moves on by the away seconds as if the participant had stood still, a selection that fell due and was missed
// entirely is skipped (SelectionBreak.CatchUp), and a session whose time ran out ends. A selection that was running uses the time on its countdown, and what is left of it passes in foraging when the
// break is over. The logger's clock moves with it and an `away` event says how far (DataLogger.AdvanceClock). Created by GameManager; none when the session allows the pause.
public class AwayCatchUp : MonoBehaviour
{
    private const float FocusMinimumSeconds = 0.5f;          // a shorter loss of focus (an alt-tab and back) is not time away

    private SessionConfig _config;
    private SunController _sun;
    private DataLogger _log;
    private SelectionBreak _selection;
    private DateTime _last;
    private bool _prevRunning;
    private float _pending;                // away seconds not yet applied (waiting for the click that returns the mouse, or for a selection to end)
    private DateTime _lostAt;              // when the focus was lost while the game ran (default: not lost)
    private float _playedSinceLost;        // game seconds that passed while the focus was away (the game ran on)
    private bool _skipGap;                 // the focus measured the away time already: the gap between frames is not counted again

    public static AwayCatchUp Create(SessionConfig config, SunController sun, DataLogger log, SelectionBreak selection)
    {
        if (config == null || config.AllowPause || sun == null)
        {
            return null;
        }

        var go = new GameObject("AwayCatchUp");
        var away = go.AddComponent<AwayCatchUp>();
        away._config = config;
        away._sun = sun;
        away._log = log;
        away._selection = selection;
        away._last = DateTime.UtcNow;
        return away;
    }

    private void OnEnable()
    {
        Application.focusChanged += HandleFocus;
    }

    private void OnDisable()
    {
        Application.focusChanged -= HandleFocus;
    }

    private void HandleFocus(bool focused)
    {
        if (!focused)
        {
            if (_prevRunning && _lostAt == default)
            {
                _lostAt = DateTime.UtcNow;
                _playedSinceLost = 0f;
            }

            return;
        }

        if (_lostAt == default)
        {
            return;
        }

        float seconds = (float)(DateTime.UtcNow - _lostAt).TotalSeconds - _playedSinceLost;
        _lostAt = default;
        if (seconds > FocusMinimumSeconds)
        {
            _pending += seconds;
            _skipGap = true;                                     // the frames that did not run are this same time
        }
    }

    private void Update()
    {
        DateTime now = DateTime.UtcNow;
        double gap = (now - _last).TotalSeconds;
        _last = now;
        bool running = Time.timeScale > 0f && !_sun.SessionComplete;
        if (_lostAt != default)
        {
            _playedSinceLost += Time.deltaTime;
        }

        if (_skipGap)
        {
            _skipGap = false;
        }
        else if (running && _prevRunning && _lostAt == default && gap > _config.AwayThresholdSeconds)
        {
            _pending += (float)(gap - Time.deltaTime);          // the frame itself already counted its deltaTime
        }

        _prevRunning = running;
        if (_pending > 0f && running && !PointerLockGuard.MouseFree)
        {
            Apply();
        }
    }

    private void Apply()
    {
        if (SelectionBreak.Active)
        {
            // a selection is running: its countdown uses the time and the session clock is held; what is left passes in foraging after the break
            float used = _selection != null ? _selection.FastForward(_pending) : 0f;
            if (used > 0f)
            {
                _pending -= used;
                _log?.AdvanceClock(used, ("seconds", (double)used), ("session", 0.0), ("skipped", new Json.Raw("[]")));
            }

            return;
        }

        float away = _pending;
        _pending = 0f;
        if (_sun.Untimed)
        {
            return;                // no time limit yet (SessionConfig.clockHeldAtStart): time away costs nothing and the logged clock does not jump
        }

        var skipped = new List<int>();
        float elapsed = _config.SessionDuration - _sun.SessionTimeRemaining;
        float session = _selection != null ? _selection.CatchUp(away, elapsed, skipped) : Mathf.Min(away, _sun.SessionTimeRemaining);
        _sun.AddSessionTime(session);
        _log?.AdvanceClock(session, ("seconds", (double)away), ("session", (double)session), ("skipped", new Json.Raw("[" + string.Join(",", skipped) + "]")));
        _selection?.LogSkipped(skipped);
    }
}
