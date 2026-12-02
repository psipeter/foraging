using System;
using UnityEngine;

// The participant's own look-speed multiplier on the mouse (the look and the selection cursor; the arrow keys stay at their fixed rates), changed in steps with [-] and [+] (LookSpeedKeys), kept in the
// browser's storage so it carries from session to session, and logged (`look_sensitivity`, by the DataLogger) at every session start and change. 1 is the configured sensitivity.
public static class LookSpeed
{
    private const string PrefsKey = "foraging.lookSpeed";
    private static float _multiplier = -1f;

    public static event Action<float, string> OnChanged;      // the new multiplier, what changed it

    public static float Multiplier
    {
        get
        {
            if (_multiplier < 0f)
            {
                try
                {
                    _multiplier = PlayerPrefs.GetFloat(PrefsKey, 1f);
                }
                catch (Exception)
                {
                    _multiplier = 1f;
                }

                if (!(_multiplier > 0f))
                {
                    _multiplier = 1f;
                }
            }

            return _multiplier;
        }
    }

    // One step up (+1) or down (-1) on a log scale, held between the config's limits; false when already at the limit.
    public static bool Step(SessionConfig config, int direction)
    {
        float step = config != null ? config.LookSpeedStep : 1.25f;
        float min = config != null ? config.LookSpeedMin : 0.25f;
        float max = config != null ? config.LookSpeedMax : 4f;
        float next = Mathf.Clamp(Multiplier * (direction > 0 ? step : 1f / step), min, max);
        next = Mathf.Round(next * 1000f) / 1000f;
        if (Mathf.Approximately(next, Multiplier))
        {
            return false;
        }

        _multiplier = next;
        try
        {
            PlayerPrefs.SetFloat(PrefsKey, next);
            PlayerPrefs.Save();
        }
        catch (Exception)
        {
        }

        OnChanged?.Invoke(next, "key");
        return true;
    }
}
