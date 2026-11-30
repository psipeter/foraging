using System.Runtime.InteropServices;

// How many keydown events the browser page has seen for a key (Plugins/WebGL/PointerLock.jslib), which PlayerController's input gate compares across a reconnect of the mouse: Unity may go on
// holding a key whose release it never got, and a new keydown is the only sign that the participant presses it again. WebGL only: elsewhere `Count` is always 0 and the gate ignores a key until it is up.
public static class KeyEvents
{
#if UNITY_WEBGL && !UNITY_EDITOR
    [DllImport("__Internal")]
    private static extern void InstallKeyDownCounter();

    [DllImport("__Internal")]
    private static extern int KeyDownCount(string code);

    private static bool _installed;

    public static void Install()
    {
        if (!_installed)
        {
            _installed = true;
            InstallKeyDownCounter();
        }
    }

    public static int Count(string code) => _installed ? KeyDownCount(code) : 0;
#else
    public static void Install()
    {
    }

    public static int Count(string code) => 0;
#endif
}
