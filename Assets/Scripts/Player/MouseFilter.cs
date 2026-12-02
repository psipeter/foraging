using System;
using UnityEngine;

// Drops a frame's mouse movement that no hand could make: some browsers and laptops send a single huge delta (hundreds to thousands of counts in one frame, in both axes) while the mouse moves fast, and the view
// then jumps by tens of degrees. The delta is rejected whole (zeroed), not clamped, when it exceeds `mouseMaxDegreesPerSecond` (as counts per second at the base sensitivity) over the frame's time; the genuine
// fastest sweeps in the pilots were about 1,300 degrees/s, the spikes were above 1,700. The first `mouseSettleFrames` frames after a gap in use (the mouse was away, the game was paused) are dropped too, since the delta
// that comes with a return can hold a stale jump. One instance per consumer (the camera, the selection cursor); each rejection is raised as an event for the DataLogger.
public class MouseFilter
{
    public static event Action<Vector2, float, string> OnRejected;     // the raw delta (counts), the frame time, the consumer

    private const float ShortestFrame = 1f / 120f;      // a frame shorter than this is treated as this long, so a double update cannot shrink the allowance to a few counts
    private readonly string _source;
    private int _lastFrame = -10;
    private int _settle;

    public MouseFilter(string source)
    {
        _source = source;
    }

    public Vector2 Apply(SessionConfig config, Vector2 delta, float dt)
    {
        int frame = Time.frameCount;
        bool afterGap = frame - _lastFrame > 1;
        _lastFrame = frame;
        if (config == null || !config.FilterMouseSpikes)
        {
            return delta;
        }

        if (afterGap)
        {
            _settle = config.MouseSettleFrames;
        }

        if (_settle > 0)
        {
            _settle--;
            return Vector2.zero;
        }

        if (delta.magnitude > config.MaxMouseCountsPerSecond * Mathf.Max(dt, ShortestFrame))
        {
            OnRejected?.Invoke(delta, dt, _source);
            return Vector2.zero;
        }

        return delta;
    }
}
