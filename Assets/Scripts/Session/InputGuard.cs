using UnityEngine;
using UnityEngine.InputSystem;

// A key released while the window was elsewhere (an operating-system pop-up such as Sticky Keys, another window, the mouse capture lost) never sends its release to the browser, so the game
// would go on walking or harvesting until the key is pressed and released again. Whenever the window loses or regains focus, the mouse capture is lost or regained, or the pointer pause starts
// or ends, every held key is forgotten (the keyboard device is reset and the player's held input cleared): a participant still holding W has to press it again, which is the safe direction.
// A key Unity still holds that the browser says is up (its release never reached Unity, and the reset above does not clear it: the next key event brings it back) is ignored by the player until it is really
// pressed again (`input_stale`). An `input_reset` event (reason, the keys believed held in the trajectory's `keys` bits) is logged when a key was held. The trajectory's `keys` then show the release, so replay needs no change.
// Created by GameManager for every session.
public class InputGuard : MonoBehaviour
{
    private PlayerController _player;
    private DataLogger _log;
    private bool _focused = true, _mouseFree, _pointerPaused;
    private int _staleBits;                // the stale keys last reported: 1 W, 2 S, 4 A, 8 D, 16 Space

    public static InputGuard Create(PlayerController player, DataLogger log)
    {
        if (player == null)
        {
            return null;
        }

        var go = new GameObject("InputGuard");
        var guard = go.AddComponent<InputGuard>();
        guard._player = player;
        guard._log = log;
        guard._focused = Application.isFocused;
        guard._mouseFree = PointerLockGuard.MouseFree;
        guard._pointerPaused = PauseGate.Pointer;
        KeyTruth.Install();
        return guard;
    }

    private void Update()
    {
        bool focused = Application.isFocused, free = PointerLockGuard.MouseFree, paused = PauseGate.Pointer;
        string reason = null;
        if (focused != _focused)
        {
            reason = focused ? "focus_gained" : "focus_lost";
        }
        else if (free != _mouseFree)
        {
            reason = free ? "mouse_lost" : "mouse_regained";
        }
        else if (paused != _pointerPaused)
        {
            reason = paused ? "pointer_pause" : "pointer_resume";
        }

        _focused = focused;
        _mouseFree = free;
        _pointerPaused = paused;
        if (reason != null)
        {
            Reset(reason);
        }

        CheckStale();
    }

    // A key Unity holds that the browser says is up is one whose release Unity never got (the reset does not clear it: the browser's next key event brings it back): it is ignored until the
    // participant really presses it again or it is released. The browser's own key state is the truth (KeyTruth, WebGL only).
    private void CheckStale()
    {
        Keyboard keyboard = Keyboard.current;
        if (!KeyTruth.Available || keyboard == null)
        {
            return;
        }

        int bits = (keyboard.wKey.isPressed && !KeyTruth.IsDown("KeyW") ? 1 : 0) | (keyboard.sKey.isPressed && !KeyTruth.IsDown("KeyS") ? 2 : 0)
            | (keyboard.aKey.isPressed && !KeyTruth.IsDown("KeyA") ? 4 : 0) | (keyboard.dKey.isPressed && !KeyTruth.IsDown("KeyD") ? 8 : 0)
            | (keyboard.spaceKey.isPressed && !KeyTruth.IsDown("Space") ? 16 : 0);
        if (bits == _staleBits)
        {
            return;
        }

        if (bits != 0 && (bits & ~_staleBits) != 0 && _log != null)
        {
            _log.LogEvent("input_stale", payload: Json.Obj(("keys", bits)));          // a key Unity holds that the browser does not: ignored from now
        }

        _staleBits = bits;
        _player.SetStaleKeys((bits & 1) != 0, (bits & 2) != 0, (bits & 4) != 0, (bits & 8) != 0, (bits & 16) != 0);
    }

    private void Reset(string reason)
    {
        int held = _player.HeldKeys;
        if (Keyboard.current != null)
        {
            InputSystem.ResetDevice(Keyboard.current, true);
        }

        _player.ResetInput();
        if (held != 0 && _log != null)
        {
            _log.LogEvent("input_reset", payload: Json.Obj(("reason", reason), ("keys", held)));
        }
    }
}
