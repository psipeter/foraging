using UnityEngine;
using UnityEngine.InputSystem;

// [-] and [+] (also the numpad's) lower and raise the mouse look speed (LookSpeed) while the game runs, and a pill at the bottom says the new value for a moment. Added to the player's camera object by
// CameraController, so it needs no scene wiring; the keys reach it under the same input rule as the others (none while the mouse is not connected or the game is held).
public class LookSpeedKeys : MonoBehaviour
{
    public SessionConfig sessionConfig;

    private const float ShowSeconds = 1.5f;
    private const float PillY = 110f;
    private const int SortingOrder = 51;            // above the HUD and the controls bar, below every popup
    private HintPill _pill;
    private float _hideAt;

    private void Update()
    {
        if (_pill != null && _pill.gameObject.activeSelf && Time.unscaledTime > _hideAt)
        {
            _pill.Hide();
        }

        Keyboard keyboard = Keyboard.current;
        if (sessionConfig == null || keyboard == null || Time.timeScale <= 0f || PointerLockGuard.InputBlocked)
        {
            return;
        }

        int direction = (keyboard.minusKey.wasPressedThisFrame || keyboard.numpadMinusKey.wasPressedThisFrame ? -1 : 0)
            + (keyboard.equalsKey.wasPressedThisFrame || keyboard.numpadPlusKey.wasPressedThisFrame ? 1 : 0);
        if (direction == 0)
        {
            return;
        }

        LookSpeed.Step(sessionConfig, direction);
        if (_pill == null)
        {
            _pill = HintPill.Create(UiStyle.Canvas("LookSpeed", null, SortingOrder).transform, "LookSpeedPill", PillY, 0.7f);
        }

        _pill.Show($"Look speed {LookSpeed.Multiplier:0.##}x   [-] slower  [+] faster");
        _hideAt = Time.unscaledTime + ShowSeconds;
    }
}
