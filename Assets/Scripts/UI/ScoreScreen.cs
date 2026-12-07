using System.Collections;
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

// The screen at the end of a session: "Session 3 of 4", the points of that session very large in a panel, and under a rule the prompt
// as the last line of the panel. The world stays behind it and the camera turns slowly, so it is not a still frame. The music (UI/Music.cs) starts with it. Built at runtime.
public class ScoreScreen : MonoBehaviour
{
    private const float DegreesPerSecond = 3.5f;

    public static event System.Action<int> OnStarShown;          // a star filled (0 to 4): the feedback audio plays the fruit blip at the pitch of that star's share of the reward range


    private TextMeshProUGUI _total, _selection, _foragingText, _totalLabel;
    private CanvasGroup _hint;
    private float _moneyPer100;
    private float _foraging, _selectionPoints;
    private RectTransform[] _starGroups;
    private Image[] _starFills;
    private TextMeshProUGUI[] _starScores;
    private bool[] _popped;
    private Image _flash;
    private float _starsY;
    private StarPlan _plan;
    private bool _hasStars;
    private CanvasGroup _scrimGroup, _panelGroup;
    private RectTransform _panelRect;
    private Vector2 _panelHome;

    // `foraging` and `selection` are the two parts of the session's points. With `split` (a session that has selections) the total is shown in the middle with the two parts
    // smaller on either side, and after a moment the three count up together from zero (the selection points stay hidden until now). `config` (optional) supplies the captions under
    // the foraging and the selection points and a note centred under the total (SessionConfig.scoreCaption*, scoreNote), and the star rating (SessionConfig.scoreBar*, scoreStar*).
    public static ScoreScreen Show(string partLabel, float foraging, float selection, bool split, string prompt, CameraController camera, SessionConfig config = null)
    {
        Canvas canvas = UiStyle.Canvas("ScoreScreen", null, 4100);
        var screen = canvas.gameObject.AddComponent<ScoreScreen>();
        screen.Build(canvas.transform, partLabel, foraging, selection, split, prompt, config);
        screen.StartCoroutine(screen.Appear());
        if (camera != null)
        {
            screen.StartCoroutine(screen.Drift(camera));
        }

        if (split)
        {
            screen.StartCoroutine(screen.CountUp());
        }

        return screen;
    }

    private void Build(Transform canvas, string partLabel, float foraging, float selection, bool split, string prompt, SessionConfig config)
    {
        _foraging = foraging;
        _selectionPoints = selection;
        string note = split && config != null ? config.ScoreNote : "";
        _hasStars = split && config != null && config.ScoreBarMarks.Length >= 2;
        // Every item is placed from the panel's top edge (the top stays put) or, for the prompt, from its bottom edge, so a note or the stars only make the panel taller.
        _moneyPer100 = split && config != null ? config.ScoreMoneyPer100Points : 0f;
        float moneyShift = _moneyPer100 > 0f ? 34f : 0f;                           // the label under the total ("points" / "bonus") pushes the note or the stars down
        float starsY = 372f + (_moneyPer100 > 0f ? 14f : 0f);                                           // the stars' centre, from the panel's top
        float ruleFromTop = _hasStars ? starsY + 229f + (_moneyPer100 > 0f ? DollarRow : 0f) : (note.Length > 0 ? 435f : 335f) + moneyShift;
        float height = ruleFromTop + 170f;
        float top = height / 2f;
        _scrimGroup = UiStyle.Image(canvas, "Scrim", new Color(0.04f, 0.05f, 0.07f, 0.34f), Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero).gameObject.AddComponent<CanvasGroup>();
        _scrimGroup.blocksRaycasts = false;
        _panelHome = new Vector2(0f, 330f + Mathf.Max(0f, height - 700f) * 0.45f - top);          // a tall panel (the stars) also rises, so its bottom stays on the screen
        Transform panel = UiStyle.Rounded(canvas, "Panel", UiStyle.Glass, _panelHome.x, _panelHome.y, 900f, height, UiStyle.PanelRadius).transform;
        _panelRect = (RectTransform)panel;
        _panelGroup = panel.gameObject.AddComponent<CanvasGroup>();
        UiStyle.Eyebrow(panel, $"{partLabel} complete", 0f, top - 58f, 780f, TextAlignmentOptions.Center);
        _total = UiStyle.Text(panel, "Points", split ? "0" : $"{foraging + selection:F0}", split ? 190f : 230f, TextAlignmentOptions.Center, 0f, top - 220f, split ? 460f : 780f, 260f);
        _total.font = UiStyle.DisplayFont;
        if (split)
        {
            const float sideX = 335f;
            UiStyle.Eyebrow(panel, "foraging", -sideX, top - 170f, 170f, TextAlignmentOptions.Center).color = UiStyle.ForagingTint;
            _foragingText = UiStyle.Text(panel, "Foraging", "0", 66f, TextAlignmentOptions.Center, -sideX, top - 230f, 170f, 100f, UiStyle.Muted);
            _foragingText.font = UiStyle.DisplayFont;
            UiStyle.Eyebrow(panel, "selection", sideX, top - 170f, 170f, TextAlignmentOptions.Center).color = UiStyle.SelectionTint;
            _selection = UiStyle.Text(panel, "Selection", "0", 66f, TextAlignmentOptions.Center, sideX, top - 230f, 170f, 100f, UiStyle.Muted);
            _selection.font = UiStyle.DisplayFont;
            Caption(panel, config != null ? config.ScoreCaptionForaging : "", -sideX, top - 320f, 190f, 90f);
            Caption(panel, config != null ? config.ScoreCaptionSelection : "", sideX, top - 320f, 190f, 90f);
        }

        if (_moneyPer100 > 0f)
        {
            _totalLabel = UiStyle.Eyebrow(panel, "points", 0f, top - 322f, 460f, TextAlignmentOptions.Center);          // the total cycles between points and the bonus in dollars (CycleTotal)
            _totalLabel.color = UiStyle.Muted;
        }

        if (_hasStars)
        {
            _plan = PlanStars(foraging + selection, config);
            BuildStars(panel, top - starsY, config);
        }
        else if (note.Length > 0)
        {
            TextMeshProUGUI noteText = UiStyle.Text(panel, "Note", UiStyle.Chips(note), 28f, TextAlignmentOptions.Center, 0f, top - 375f - moneyShift, 780f, 44f, UiStyle.Ink);
            noteText.richText = true;
        }

        UiStyle.Rounded(panel, "Rule", new Color(1f, 1f, 1f, 0.16f), 0f, top - ruleFromTop, 780f, 2f, 1f);
        TextMeshProUGUI promptText = UiStyle.Text(panel, "Prompt", UiStyle.Chips(prompt), 34f, TextAlignmentOptions.Center, 0f, 98f - top, 780f, 56f, UiStyle.Ink);
        promptText.richText = true;
    }

    // The star rating (PI, 2026-12-07): five stars, empty at first, each filling (a pop) as the counting points pass its threshold; under each its threshold; under the stars the two benchmarks
    // (names left and right, with a line each); under those a hint on the rating, which fades in when the count ends. The thresholds are in StarPlan.
    private const float StarSize = 72f, StarPitch = 132f, DollarRow = 30f;          // DollarRow: the room for the dollar value under each star's points, when the session has a money rate
    private static readonly Color StarEmpty = new Color(1f, 1f, 1f, 0.16f);
    private static Color StarPartial => new Color(UiStyle.PointsHighlight.r, UiStyle.PointsHighlight.g, UiStyle.PointsHighlight.b, 0.6f);          // a star still filling
    private static readonly int[] SparkCount = { 4, 6, 8, 10, 14 };          // the sparkles of each star's pop: more for each star won

    private struct StarPlan
    {
        public float[] Threshold;                 // the points at which star 1 to 5 appear (0, the first mark, then every scoreStarStep of the gap, rounded)
        public int Stars;                         // the stars the final points earn
        public float Points, First, Second;
        public List<float> From, To, Seconds;     // the count-up's segments: from one star's threshold to the next, then to the final points
        public List<bool> Last;
        public float[] PopAt;                     // when (seconds into the count) each earned star appears
        public float Total;
    }

    private static float RoundTo(float value, float step)
    {
        return Mathf.Round(value / Mathf.Max(step, 1f)) * Mathf.Max(step, 1f);
    }

    // Star 1 always; star 2 at the first mark (the unselective forager); stars 3 to 5 one scoreStarStep of the gap further each. The count-up runs in segments of slowly
    // lengthening duration (0.40 s, 0.47 s, ...) so the stars appear at steadily growing intervals whatever the thresholds' spacing; the last segment eases out.
    private static StarPlan PlanStars(float points, SessionConfig config)
    {
        float first = config.ScoreBarMarks[0];
        float second = Mathf.Max(config.ScoreBarMarks[1], first + 1f);
        var plan = new StarPlan { Points = points, First = first, Second = second, Threshold = new float[5], From = new List<float>(), To = new List<float>(), Seconds = new List<float>(), Last = new List<bool>() };
        for (int k = 1; k < 5; k++)
        {
            plan.Threshold[k] = RoundTo(first + (k - 1) * config.ScoreStarStep * (second - first), config.ScoreStarRounding);
        }

        plan.Stars = 1;
        for (int k = 1; k < 5; k++)
        {
            if (points >= plan.Threshold[k])
            {
                plan.Stars = k + 1;
            }
        }

        var stops = new List<float> { 0f };
        for (int k = 1; k < plan.Stars; k++)
        {
            stops.Add(plan.Threshold[k]);
        }

        if (points > stops[stops.Count - 1])
        {
            stops.Add(points);
        }

        float at = 0f;
        var segmentStart = new List<float>();
        for (int i = 0; i < stops.Count - 1; i++)
        {
            float seconds = 0.4f + 0.07f * i;
            bool last = i == stops.Count - 2 && Mathf.Approximately(stops[i + 1], points);
            if (last)
            {
                float room = (plan.Stars < 5 ? plan.Threshold[plan.Stars] : second) - stops[i];
                seconds *= Mathf.Clamp((points - stops[i]) / Mathf.Max(room, 1f), 0.35f, 1f);
            }

            plan.From.Add(stops[i]);
            plan.To.Add(stops[i + 1]);
            plan.Seconds.Add(seconds);
            plan.Last.Add(last);
            segmentStart.Add(at);
            at += seconds;
        }

        plan.Total = at;
        plan.PopAt = new float[plan.Stars];
        for (int k = 1; k < plan.Stars; k++)
        {
            plan.PopAt[k] = segmentStart[k - 1] + plan.Seconds[k - 1];
        }

        return plan;
    }

    // The points shown `time` seconds into the count.
    private static float PointsAt(StarPlan plan, float time)
    {
        float at = 0f;
        for (int i = 0; i < plan.Seconds.Count; i++)
        {
            if (time < at + plan.Seconds[i] || i == plan.Seconds.Count - 1)
            {
                float u = Mathf.Clamp01((time - at) / plan.Seconds[i]);
                if (plan.Last[i])
                {
                    u = 1f - (1f - u) * (1f - u);
                }

                return Mathf.Lerp(plan.From[i], plan.To[i], u);
            }

            at += plan.Seconds[i];
        }

        return 0f;
    }

    private string HintText(SessionConfig config)
    {
        string[] hints = config.ScoreStarHints;
        if (_plan.Stars > hints.Length)
        {
            return "";
        }

        int more = Mathf.RoundToInt(100f * (_plan.Points - _plan.First) / Mathf.Max(_plan.First, 1f));
        int percent = Mathf.RoundToInt(100f * _plan.Points / _plan.Second);
        return hints[_plan.Stars - 1].Replace("{more}", more.ToString()).Replace("{pct}", percent.ToString());
    }

    private void BuildStars(Transform panel, float y, SessionConfig config)
    {
        _starGroups = new RectTransform[5];
        _starFills = new Image[5];
        _starScores = new TextMeshProUGUI[5];
        _popped = new bool[5];
        _starsY = y;
        Sprite star = StarSprite();
        for (int k = 0; k < 5; k++)
        {
            float x = (k - 2) * StarPitch;
            var holder = new GameObject("Star", typeof(RectTransform));          // the empty star and its fill, scaled and turned together by the pop
            holder.transform.SetParent(panel, false);
            _starGroups[k] = UiStyle.Place((RectTransform)holder.transform, x, y, StarSize, StarSize);
            Image empty = UiStyle.Rounded(holder.transform, "StarEmpty", StarEmpty, 0f, 0f, StarSize, StarSize, 1f);
            empty.sprite = star;
            empty.type = Image.Type.Simple;
            Image fill = UiStyle.Rounded(holder.transform, "StarFill", StarPartial, 0f, 0f, StarSize, StarSize, 1f);
            fill.sprite = star;
            fill.type = Image.Type.Filled;
            fill.fillMethod = Image.FillMethod.Vertical;
            fill.fillOrigin = (int)Image.OriginVertical.Bottom;
            fill.fillAmount = 0f;
            _starFills[k] = fill;
            _starScores[k] = UiStyle.Text(panel, "StarScore", $"{_plan.Threshold[k]:F0}", 24f, TextAlignmentOptions.Center, x, y - 62f, 120f, 32f, UiStyle.Muted);
            if (_moneyPer100 > 0f)
            {
                UiStyle.Text(panel, "StarDollars", $"${_plan.Threshold[k] * _moneyPer100 / 100f:F2}", 20f, TextAlignmentOptions.Center, x, y - 90f, 120f, 28f, new Color(UiStyle.PointsHighlight.r, UiStyle.PointsHighlight.g, UiStyle.PointsHighlight.b, 0.85f));          // what the star is worth
            }
        }

        _flash = UiStyle.Rounded(panel, "Flash", new Color(UiStyle.PointsHighlight.r, UiStyle.PointsHighlight.g, UiStyle.PointsHighlight.b, 0f), 0f, 0f, _panelRect.sizeDelta.x, _panelRect.sizeDelta.y, UiStyle.PanelRadius);          // the finale's tint over the panel
        _flash.transform.SetAsFirstSibling();
        _flash.raycastTarget = false;

        float down = _moneyPer100 > 0f ? DollarRow : 0f;

        var group = new GameObject("Hint", typeof(RectTransform), typeof(CanvasGroup));          // fades in after the count
        group.transform.SetParent(panel, false);
        UiStyle.Place((RectTransform)group.transform, 0f, y - 150f - down, 780f, 90f);
        _hint = group.GetComponent<CanvasGroup>();
        _hint.alpha = 0f;
        UiStyle.Rounded(group.transform, "HintBack", new Color(1f, 1f, 1f, 0.07f), 0f, 0f, 780f, 90f, 12f);
        TextMeshProUGUI text = UiStyle.Text(group.transform, "HintText", UiStyle.Chips(HintText(config)), 22f, TextAlignmentOptions.Center, 0f, 0f, 740f, 86f, UiStyle.Ink);
        text.richText = true;
        text.textWrappingMode = TextWrappingModes.Normal;
    }

    private static Sprite _starSprite;

    // A white five-pointed star (the rating), anti-aliased by 4 x 4 supersampling of a point-in-polygon test.
    private static Sprite StarSprite()
    {
        if (_starSprite != null)
        {
            return _starSprite;
        }

        const int size = 128, sub = 4;
        var corners = new Vector2[10];
        for (int i = 0; i < 10; i++)
        {
            float radius = i % 2 == 0 ? 0.48f : 0.21f;
            float angle = Mathf.Deg2Rad * (90f + 36f * i);
            corners[i] = new Vector2(0.5f + radius * Mathf.Cos(angle), 0.5f + radius * Mathf.Sin(angle) - 0.02f);
        }

        var texture = new Texture2D(size, size, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
        var pixels = new Color32[size * size];
        for (int y = 0; y < size; y++)
        {
            for (int x = 0; x < size; x++)
            {
                int hits = 0;
                for (int sy = 0; sy < sub; sy++)
                {
                    for (int sx = 0; sx < sub; sx++)
                    {
                        var p = new Vector2((x + (sx + 0.5f) / sub) / size, (y + (sy + 0.5f) / sub) / size);
                        bool inside = false;
                        for (int i = 0, j = 9; i < 10; j = i++)
                        {
                            if ((corners[i].y > p.y) != (corners[j].y > p.y) && p.x < (corners[j].x - corners[i].x) * (p.y - corners[i].y) / (corners[j].y - corners[i].y) + corners[i].x)
                            {
                                inside = !inside;
                            }
                        }

                        hits += inside ? 1 : 0;
                    }
                }

                pixels[y * size + x] = new Color32(255, 255, 255, (byte)(255 * hits / (sub * sub)));
            }
        }

        texture.SetPixels32(pixels);
        texture.Apply();
        _starSprite = Sprite.Create(texture, new Rect(0f, 0f, size, size), new Vector2(0.5f, 0.5f), 100f);
        return _starSprite;
    }

    // While the points count, each star not yet won fills from the bottom with the share of its range passed (star 1 is won at once); the one the final points fall short of stays part full.
    private void UpdateFills(float points)
    {
        for (int k = 1; k < 5; k++)
        {
            if (!_popped[k])
            {
                _starFills[k].fillAmount = Mathf.Clamp01((points - _plan.Threshold[k - 1]) / Mathf.Max(_plan.Threshold[k] - _plan.Threshold[k - 1], 1f));
            }
        }
    }

    private static float Keyed(float u, float a, float b, float c, float d)
    {
        float Smooth(float x) { return Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(x)); }
        return u < 0.35f ? Mathf.Lerp(a, b, Smooth(u / 0.35f)) : u < 0.7f ? Mathf.Lerp(b, c, Smooth((u - 0.35f) / 0.35f)) : Mathf.Lerp(c, d, Smooth((u - 0.7f) / 0.3f));
    }

    // A won star appears white-hot, grows to 1.75 times its size with a wobble and settles; a ring and sparkles leave it, the label under it lights up; the fifth star starts the finale.
    private IEnumerator PopStar(int k)
    {
        _popped[k] = true;
        Image fill = _starFills[k];
        fill.fillAmount = 1f;
        _starScores[k].color = UiStyle.Ink;
        OnStarShown?.Invoke(k);
        Vector2 at = _starGroups[k].anchoredPosition;
        StartCoroutine(Ring(at));
        for (int i = 0; i < SparkCount[k]; i++)
        {
            StartCoroutine(Spark(at, (i + Random.value * 0.4f) / SparkCount[k] * Mathf.PI * 2f, 56f + Random.value * (38f + 9f * k)));
        }

        if (k == 4)
        {
            StartCoroutine(Finale());
        }

        const float seconds = 0.42f;
        RectTransform group = _starGroups[k];
        for (float e = 0f; e < seconds; e += Time.unscaledDeltaTime)
        {
            float u = e / seconds;
            group.localScale = Vector3.one * Keyed(u, 0.6f, 1.75f, 0.93f, 1f);
            group.localRotation = Quaternion.Euler(0f, 0f, Keyed(u, -14f, 9f, -4f, 0f));
            fill.color = Color.Lerp(Color.white, UiStyle.PointsHighlight, Mathf.Clamp01(e / 0.15f));
            yield return null;
        }

        group.localScale = Vector3.one;
        group.localRotation = Quaternion.identity;
        fill.color = UiStyle.PointsHighlight;
    }

    private static Sprite _ringSprite;

    private static Sprite RingSprite()
    {
        if (_ringSprite != null)
        {
            return _ringSprite;
        }

        const int size = 128;
        var texture = new Texture2D(size, size, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
        var pixels = new Color32[size * size];
        for (int y = 0; y < size; y++)
        {
            for (int x = 0; x < size; x++)
            {
                float r = Vector2.Distance(new Vector2((x + 0.5f) / size, (y + 0.5f) / size), new Vector2(0.5f, 0.5f));
                float alpha = Mathf.Clamp01((0.5f - r) * size) * Mathf.Clamp01((r - 0.42f) * size);          // a ring of width 0.08, anti-aliased at both edges
                pixels[y * size + x] = new Color32(255, 255, 255, (byte)(255f * alpha));
            }
        }

        texture.SetPixels32(pixels);
        texture.Apply();
        _ringSprite = Sprite.Create(texture, new Rect(0f, 0f, size, size), new Vector2(0.5f, 0.5f), 100f);
        return _ringSprite;
    }

    // A ring grows from a won star and fades.
    private IEnumerator Ring(Vector2 at)
    {
        Image ring = UiStyle.Rounded(_panelRect, "Halo", UiStyle.PointsHighlight, at.x, at.y, StarSize, StarSize, 1f);
        ring.sprite = RingSprite();
        ring.type = Image.Type.Simple;
        ring.raycastTarget = false;
        const float seconds = 0.52f;
        for (float e = 0f; e < seconds; e += Time.unscaledDeltaTime)
        {
            float u = e / seconds;
            ring.rectTransform.localScale = Vector3.one * Mathf.Lerp(0.7f, 2.3f, 1f - (1f - u) * (1f - u));
            ring.color = new Color(UiStyle.PointsHighlight.r, UiStyle.PointsHighlight.g, UiStyle.PointsHighlight.b, 0.9f * (1f - u));
            yield return null;
        }

        Destroy(ring.gameObject);
    }

    // One sparkle flies out of a won star in `angle` for `distance` and shrinks away.
    private IEnumerator Spark(Vector2 at, float angle, float distance)
    {
        float size = 6f + Random.value * 7f;
        Color[] colours = { UiStyle.PointsHighlight, new Color(1f, 0.9f, 0.5f), Color.white };
        Color colour = colours[Random.Range(0, colours.Length)];
        Image dot = UiStyle.Rounded(_panelRect, "Spark", colour, at.x, at.y, size, size, size / 2f);
        dot.raycastTarget = false;
        float seconds = 0.52f + Random.value * 0.22f;
        var direction = new Vector2(Mathf.Cos(angle), Mathf.Sin(angle));
        for (float e = 0f; e < seconds; e += Time.unscaledDeltaTime)
        {
            float u = e / seconds, out3 = 1f - (1f - u) * (1f - u) * (1f - u);
            dot.rectTransform.anchoredPosition = at + direction * distance * out3;
            dot.rectTransform.localScale = Vector3.one * Mathf.Lerp(1f, 0.2f, u);
            dot.color = new Color(colour.r, colour.g, colour.b, 1f - u);
            yield return null;
        }

        Destroy(dot.gameObject);
    }

    // The fifth star: the five stars pulse left to right, the panel is tinted for a moment and confetti falls from the row.
    private IEnumerator Finale()
    {
        for (int k = 0; k < 5; k++)
        {
            StartCoroutine(Pulse(k, k * 0.07f));
        }

        for (int i = 0; i < 26; i++)
        {
            StartCoroutine(Confetti(i));
        }

        const float seconds = 0.65f;
        for (float e = 0f; e < seconds; e += Time.unscaledDeltaTime)
        {
            _flash.color = new Color(UiStyle.PointsHighlight.r, UiStyle.PointsHighlight.g, UiStyle.PointsHighlight.b, 0.2f * (1f - e / seconds));
            yield return null;
        }

        _flash.color = new Color(UiStyle.PointsHighlight.r, UiStyle.PointsHighlight.g, UiStyle.PointsHighlight.b, 0f);
    }

    private IEnumerator Pulse(int k, float delay)
    {
        yield return new WaitForSecondsRealtime(delay);
        const float seconds = 0.3f;
        for (float e = 0f; e < seconds; e += Time.unscaledDeltaTime)
        {
            _starGroups[k].localScale = Vector3.one * (1f + 0.28f * Mathf.Sin(Mathf.PI * e / seconds));
            yield return null;
        }

        _starGroups[k].localScale = Vector3.one;
    }

    // One piece of confetti falls from the star row, drifting, turning and fading.
    private IEnumerator Confetti(int i)
    {
        Color[] colours = { UiStyle.PointsHighlight, UiStyle.SelectionTint, UiStyle.ForagingTint, Color.white };
        float width = 5f * StarPitch, w = 6f + Random.value * 6f;
        Vector2 at = new Vector2((Random.value - 0.5f) * width, _starsY + 40f);
        Image piece = UiStyle.Rounded(_panelRect, "Confetti", colours[i % colours.Length], at.x, at.y, w, w * 1.6f, 1f);
        piece.raycastTarget = false;
        yield return new WaitForSecondsRealtime(Random.value * 0.15f);
        float seconds = 0.9f + Random.value * 0.6f, fall = 105f + Random.value * 105f, drift = (Random.value - 0.5f) * 90f, turn = Random.value * 540f;
        for (float e = 0f; e < seconds; e += Time.unscaledDeltaTime)
        {
            float u = e / seconds;
            piece.rectTransform.anchoredPosition = at + new Vector2(drift * u, -fall * u * u);
            piece.rectTransform.localRotation = Quaternion.Euler(0f, 0f, turn * u);
            piece.color = new Color(piece.color.r, piece.color.g, piece.color.b, 1f - u);
            yield return null;
        }

        Destroy(piece.gameObject);
    }

    // The scrim and panel fade in while the panel rises and grows a little, as an instruction popup does.
    private IEnumerator Appear()
    {
        for (float t = 0f; t < InstructionsScreen.FadeIn; t += Time.unscaledDeltaTime)
        {
            InstructionsScreen.Enter(_scrimGroup, _panelGroup, _panelRect, _panelHome, t);
            yield return null;
        }

        InstructionsScreen.Enter(_scrimGroup, _panelGroup, _panelRect, _panelHome, InstructionsScreen.FadeIn);
    }

    private static void Caption(Transform panel, string text, float x, float y, float w, float h)
    {
        if (text.Length == 0)
        {
            return;
        }

        TextMeshProUGUI caption = UiStyle.Text(panel, "Caption", UiStyle.Chips(text), 22f, TextAlignmentOptions.Top, x, y, w, h, UiStyle.Muted);
        caption.richText = true;
        caption.textWrappingMode = TextWrappingModes.Normal;
    }

    // The foraging points, the selection points and the total count up together from zero; the total punches when they land. With stars the count runs along the star plan (the first star
    // appears at once, the others as the points pass their thresholds); otherwise it is one ease-out.
    private IEnumerator CountUp()
    {
        const float delay = 0.8f, seconds = 1.4f;
        yield return new WaitForSecondsRealtime(delay);
        float total = _foraging + _selectionPoints;
        if (_hasStars)
        {
            int shown = -1;
            for (float elapsed = 0f; elapsed < _plan.Total; elapsed += Time.unscaledDeltaTime)
            {
                float shownPoints = PointsAt(_plan, elapsed);
                SetNumbers(total > 0f ? shownPoints / total : 1f);
                UpdateFills(shownPoints);
                while (shown + 1 < _plan.Stars && elapsed >= _plan.PopAt[shown + 1])
                {
                    shown++;
                    StartCoroutine(PopStar(shown));
                }

                yield return null;
            }

            while (shown + 1 < _plan.Stars)
            {
                shown++;
                StartCoroutine(PopStar(shown));
            }

            UpdateFills(total);
        }
        else
        {
            float elapsed = 0f;
            while (elapsed < seconds)
            {
                elapsed += Time.unscaledDeltaTime;
                float t = Mathf.Clamp01(elapsed / seconds);
                SetNumbers(1f - (1f - t) * (1f - t) * (1f - t));
                yield return null;
            }
        }

        SetNumbers(1f);
        RectTransform rect = _total.rectTransform;
        for (float e = 0f; e < 0.25f; e += Time.unscaledDeltaTime)
        {
            rect.localScale = Vector3.one * Mathf.Lerp(1.12f, 1f, e / 0.25f);
            yield return null;
        }

        rect.localScale = Vector3.one;
        if (_totalLabel != null)
        {
            StartCoroutine(CycleTotal());
        }

        if (_hint != null)
        {
            yield return new WaitForSecondsRealtime(0.25f);
            for (float e = 0f; e < 0.6f; e += Time.unscaledDeltaTime)
            {
                _hint.alpha = Mathf.SmoothStep(0f, 1f, e / 0.6f);
                yield return null;
            }

            _hint.alpha = 1f;
        }
    }

    // With a money rate the big total alternates between the points and the bonus in dollars (PI, 2026-12-07): every CycleSeconds it flips about its horizontal axis, the label under it
    // ("points", "bonus") and its colour changing at the middle of the flip. Starts when the count ends.
    private const float CycleSeconds = 2f, FlipSeconds = 0.12f;

    private IEnumerator CycleTotal()
    {
        Color pointsColour = _total.color;
        float pointsSize = _total.fontSize;
        float points = _foraging + _selectionPoints;
        _total.textWrappingMode = TextWrappingModes.NoWrap;
        bool dollars = false;
        RectTransform rect = _total.rectTransform;
        while (true)
        {
            yield return new WaitForSecondsRealtime(CycleSeconds);
            for (float e = 0f; e < FlipSeconds; e += Time.unscaledDeltaTime)
            {
                rect.localScale = new Vector3(1f, 1f - e / FlipSeconds, 1f);
                yield return null;
            }

            dollars = !dollars;
            _total.text = dollars ? $"${points * _moneyPer100 / 100f:F2}" : $"{points:F0}";
            _total.fontSize = Mathf.Min(pointsSize, 780f / _total.text.Length);          // a longer text gets a smaller size, so it stays on one line in the box
            _total.color = dollars ? UiStyle.PointsHighlight : pointsColour;
            _totalLabel.text = dollars ? "bonus" : "points";
            _totalLabel.color = dollars ? UiStyle.PointsHighlight : UiStyle.Muted;
            for (float e = 0f; e < FlipSeconds; e += Time.unscaledDeltaTime)
            {
                rect.localScale = new Vector3(1f, e / FlipSeconds, 1f);
                yield return null;
            }

            rect.localScale = Vector3.one;
        }
    }

    private void SetNumbers(float fraction)
    {
        _foragingText.text = $"{_foraging * fraction:F0}";
        _selection.text = $"{_selectionPoints * fraction:F0}";
        _total.text = $"{(_foraging + _selectionPoints) * fraction:F0}";
    }

    private IEnumerator Drift(CameraController camera)
    {
        float yaw = camera.Yaw;
        float pitch = camera.Pitch;
        while (true)
        {
            yaw += DegreesPerSecond * Time.unscaledDeltaTime;
            camera.SetView(yaw, pitch);
            yield return null;
        }
    }
}
