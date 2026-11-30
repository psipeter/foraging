using System.Runtime.InteropServices;

// Which keys the browser says are down (event.code, tracked on the window by Plugins/WebGL/PointerLock.jslib), against which InputGuard checks the keys Unity holds. WebGL only: elsewhere
// `Available` is false and nothing is checked.
public static class KeyTruth
{
#if UNITY_WEBGL && !UNITY_EDITOR
    [DllImport("__Internal")]
    private static extern void InstallKeyTracker();

    [DllImport("__Internal")]
    private static extern int IsKeyDown(string code);

    private static bool _installed;

    public static bool Available => true;

    public static void Install()
    {
        if (!_installed)
        {
            _installed = true;
            InstallKeyTracker();
        }
    }

    public static bool IsDown(string code) => IsKeyDown(code) == 1;
#else
    public static bool Available => false;

    public static void Install()
    {
    }

    public static bool IsDown(string code) => false;
#endif
}
