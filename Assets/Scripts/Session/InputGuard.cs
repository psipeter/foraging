using UnityEngine;
using UnityEngine.InputSystem;

// A key released while the window was elsewhere (an operating-system pop-up such as Sticky Keys, another window, the mouse capture lost) never sends its release to the browser, so the game
// would go on walking or harvesting until the key is pressed and released again. Whenever the window loses or regains focus, the mouse capture is lost or regained, or the pointer pause starts
// or ends, every held key is forgotten (the keyboard device is reset and the player's held input cleared): a participant still holding W has to press it again, which is the safe direction.
// An `input_reset` event (reason, the keys believed held in the trajectory's `keys` bits) is logged when a key was held. The trajectory's `keys` then show the release, so replay needs no change.
// Created by GameManager for every session.
public class InputGuard : MonoBehaviour
{
    private PlayerController _player;
    private DataLogger _log;
    private bool _focused = true, _mouseFree, _pointerPaused;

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
