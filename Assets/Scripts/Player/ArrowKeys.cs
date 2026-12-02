using UnityEngine;
using UnityEngine.InputSystem;

// The four arrow keys as one axis (x right, y up), for looking with the keyboard (CameraController) and for moving the selection cursor (SelectionStage), alongside the mouse. It is read once a frame,
// so every reader and the DataLogger see the same value, and it follows the same input rule as the walking keys (PlayerController.UpdateInputGate): zero while the mouse is not connected
// (PointerLockGuard.InputBlocked), and a key that is down at the moment the mouse comes back is ignored until it is up or the browser sees it pressed again (KeyEvents), since a release
// that happened while the mouse was away may never have reached Unity.
public static class ArrowKeys
{
    private static readonly string[] Codes = { "ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown" };
    private static readonly bool[] Ignored = new bool[4];
    private static readonly int[] Downs = new int[4];
    private static bool _blocked;
    private static int _frame = -1;
    private static Vector2 _axis;

    public static Vector2 Axis
    {
        get
        {
            if (Time.frameCount != _frame)
            {
                _frame = Time.frameCount;
                _axis = Read();
            }

            return _axis;
        }
    }

    private static bool Down(Keyboard keyboard, int i)
    {
        switch (i)
        {
            case 0: return keyboard.leftArrowKey.isPressed;
            case 1: return keyboard.rightArrowKey.isPressed;
            case 2: return keyboard.upArrowKey.isPressed;
            default: return keyboard.downArrowKey.isPressed;
        }
    }

    private static Vector2 Read()
    {
        Keyboard keyboard = Keyboard.current;
        if (keyboard == null)
        {
            return Vector2.zero;
        }

        bool blocked = PointerLockGuard.InputBlocked;
        if (blocked != _blocked)
        {
            _blocked = blocked;
            if (!blocked)
            {
                for (int i = 0; i < 4; i++)
                {
                    Ignored[i] = Down(keyboard, i);
                    Downs[i] = KeyEvents.Count(Codes[i]);
                }
            }
        }

        if (blocked)
        {
            return Vector2.zero;
        }

        var held = new bool[4];
        for (int i = 0; i < 4; i++)
        {
            Ignored[i] &= Down(keyboard, i) && KeyEvents.Count(Codes[i]) == Downs[i];
            held[i] = !Ignored[i] && Down(keyboard, i);
        }

        return new Vector2((held[1] ? 1f : 0f) - (held[0] ? 1f : 0f), (held[2] ? 1f : 0f) - (held[3] ? 1f : 0f));
    }
}
