using System;
using System.Collections.Generic;
using UnityEngine;

// With SessionConfig.allowPause off the game never pauses for the participant (docs/DECISIONS.md "No pause offered"). A hidden or backgrounded browser tab stops the game's frames, though, so the
// time the participant was away is played through here, on their return: a gap of more than `awayThresholdSeconds` between frames (by the wall clock) while the game was running is time away.
// It is applied when the mouse is back (the click that returns it, PointerLockGuard), or at once if the mouse was never lost: the session clock (and so the sun and the selection schedule)
// moves on by the away seconds as if the participant had stood still, a selection that fell due and was missed entirely is skipped (SelectionBreak.CatchUp), and a session whose time ran out
// ends. The logger's clock moves with it and an `away` event says how far (DataLogger.AdvanceClock). Created by GameManager; none when the session allows the pause.
public class AwayCatchUp : MonoBehaviour
{
    private SessionConfig _config;
    private SunController _sun;
    private DataLogger _log;
    private SelectionBreak _selection;
    private DateTime _last;
    private bool _prevRunning;
    private float _pending;                // away seconds not yet applied (waiting for the click that returns the mouse)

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

    private void Update()
    {
        DateTime now = DateTime.UtcNow;
        double gap = (now - _last).TotalSeconds;
        _last = now;
        bool running = Time.timeScale > 0f && !_sun.SessionComplete;
        if (running && _prevRunning && gap > _config.AwayThresholdSeconds)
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
        float away = _pending;
        _pending = 0f;
        var skipped = new List<int>();
        float session = 0f;
        double clock;
        if (SelectionBreak.Active)
        {
            _selection?.FastForward(away);                     // a selection was running: the session clock is held, the countdown used the time
            clock = away;
        }
        else
        {
            float elapsed = _config.SessionDuration - _sun.SessionTimeRemaining;
            session = _selection != null ? _selection.CatchUp(away, elapsed, skipped) : Mathf.Min(away, _sun.SessionTimeRemaining);
            _sun.AddSessionTime(session);
            clock = session;
        }

        _log?.AdvanceClock(clock, ("seconds", (double)away), ("session", (double)session), ("skipped", new Json.Raw("[" + string.Join(",", skipped) + "]")));
        _selection?.LogSkipped(skipped);
    }
}
