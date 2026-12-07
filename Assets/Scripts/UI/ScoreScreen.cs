using System.Collections;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

// The screen at the end of a session: "Session 3 of 4", the points of that session very large in a panel, and under a rule the prompt
// as the last line of the panel. The world stays behind it and the camera turns slowly, so it is not a still frame. The music (UI/Music.cs) starts with it. Built at runtime.
public class ScoreScreen : MonoBehaviour
{
    private const float DegreesPerSecond = 3.5f;


    private TextMeshProUGUI _total, _selection, _foragingText, _barNumber, _money;
    private CanvasGroup _benchmarks;
    private float _moneyPer100;
    private RectTransform _barFill;
    private float _barLeft, _barWidth, _barFraction, _barY;
    private float _foraging, _selectionPoints;
    private CanvasGroup _scrimGroup, _panelGroup;
    private RectTransform _panelRect;
    private Vector2 _panelHome;

    // `foraging` and `selection` are the two parts of the session's points. With `split` (a session that has selections) the total is shown in the middle with the two parts
    // smaller on either side, and after a moment the three count up together from zero (the selection points stay hidden until now). `config` (optional) supplies the captions under
    // the foraging and the selection points and a note centred under the total (SessionConfig.scoreCaption*, scoreNote).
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
        bool bar = split && config != null && config.ScoreBarMarks.Length > 0;
        // Every item is placed from the panel's top edge (the top stays put) or, for the prompt, from its bottom edge, so a note or the score bar only makes the panel taller.
        _moneyPer100 = split && config != null ? config.ScoreMoneyPer100Points : 0f;
        float moneyShift = _moneyPer100 > 0f ? 34f : 0f;                           // the money line under the total pushes the note or the bar down
        BarPlan plan = bar ? PlanBar(foraging + selection, config, moneyShift) : default;
        float ruleFromTop = bar ? plan.RuleFromTop : (note.Length > 0 ? 435f : 335f) + moneyShift;
        float height = ruleFromTop + 170f;
        float top = height / 2f;
        _scrimGroup = UiStyle.Image(canvas, "Scrim", new Color(0.04f, 0.05f, 0.07f, 0.34f), Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero).gameObject.AddComponent<CanvasGroup>();
        _scrimGroup.blocksRaycasts = false;
        _panelHome = new Vector2(0f, 330f + Mathf.Max(0f, height - 700f) * 0.45f - top);          // a tall panel (the score bar) also rises, so its bottom stays on the screen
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
            _money = UiStyle.Text(panel, "Money", MoneyText(0f), 34f, TextAlignmentOptions.Center, 0f, top - 338f, 460f, 48f, UiStyle.PointsHighlight);
            _money.font = UiStyle.DisplayFont;
        }

        if (bar)
        {
            BuildBar(panel, top, plan, foraging + selection, config);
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

    // The score bar: 0 at the left, the right end a little past the best benchmark, filled to the session's points, foraging plus selection (the number inside the fill's end); the benchmarks are arrows with their labels
    // above or below the bar, alternating from the left, a mark whose label would crowd the last one on its side going a row further out; under it all a line for a hint (SessionConfig.scoreHint,
    // empty for now: the space is kept). The bar fills while the points count up (SetNumbers).
    private const float BarWidth = 640f, BarHeight = 34f, RowStep = 62f, ArrowSpace = 36f, CrowdX = 120f;

    private struct BarPlan
    {
        public float End, RuleFromTop, BarFromTop;
        public float[] X;
        public bool[] Above;
        public int[] Row;
    }

    private static BarPlan PlanBar(float points, SessionConfig config, float shift)
    {
        float[] marks = config.ScoreBarMarks;
        float best = 0f;
        foreach (float m in marks)
        {
            best = Mathf.Max(best, m);
        }

        var plan = new BarPlan { End = Mathf.Ceil(Mathf.Max(best * 1.15f, points * 1.08f) / 10f) * 10f, X = new float[marks.Length], Above = new bool[marks.Length], Row = new int[marks.Length] };
        var order = new System.Collections.Generic.List<int>();
        for (int i = 0; i < marks.Length; i++)
        {
            plan.X[i] = -BarWidth / 2f + BarWidth * Mathf.Clamp01(marks[i] / Mathf.Max(plan.End, 1f));
            order.Add(i);
        }

        order.Sort((a, b) => marks[a].CompareTo(marks[b]));
        float[] lastX = { float.NegativeInfinity, float.NegativeInfinity };      // below, above
        int[] lastRow = { 1, 1 };
        int rowsBelow = 0, rowsAbove = 0;
        for (int rank = 0; rank < order.Count; rank++)
        {
            int i = order[rank];
            bool above = rank % 2 == 1;
            int side = above ? 1 : 0;
            plan.Above[i] = above;
            plan.Row[i] = plan.X[i] - lastX[side] < CrowdX ? 1 - lastRow[side] : 0;          // crowding the last label on this side: the other row
            lastX[side] = plan.X[i];
            lastRow[side] = plan.Row[i];
            if (above)
            {
                rowsAbove = Mathf.Max(rowsAbove, plan.Row[i] + 1);
            }
            else
            {
                rowsBelow = Mathf.Max(rowsBelow, plan.Row[i] + 1);
            }
        }

        float aboveSpace = rowsAbove > 0 ? ArrowSpace + (rowsAbove - 1) * RowStep + 52f : 0f;
        float belowSpace = rowsBelow > 0 ? ArrowSpace + (rowsBelow - 1) * RowStep + 52f : 0f;
        float barTop = 365f + shift + aboveSpace;                                  // from the panel's top: below the side captions of the points, with room for the labels above the bar
        plan.BarFromTop = barTop + BarHeight / 2f;
        plan.RuleFromTop = barTop + BarHeight + belowSpace + 70f;           // and the hint line's room (about 44) before the rule
        return plan;
    }

    private void BuildBar(Transform panel, float top, BarPlan plan, float points, SessionConfig config)
    {
        float[] marks = config.ScoreBarMarks;
        string[] labels = config.ScoreBarLabels;
        float y = top - plan.BarFromTop;
        _barLeft = -BarWidth / 2f;
        _barWidth = BarWidth;
        _barY = y;
        _barFraction = Mathf.Clamp01(points / Mathf.Max(plan.End, 1f));
        UiStyle.Rounded(panel, "BarTrack", new Color(1f, 1f, 1f, 0.14f), 0f, y, BarWidth, BarHeight, BarHeight / 2f);
        _barFill = UiStyle.Rounded(panel, "BarFill", UiStyle.PointsHighlight, _barLeft, y, 0f, BarHeight, BarHeight / 2f).rectTransform;
        UiStyle.Text(panel, "BarZero", "0", 28f, TextAlignmentOptions.Right, _barLeft - 58f, y, 80f, 40f, UiStyle.Muted);
        UiStyle.Text(panel, "BarEnd", $"{plan.End:F0}", 28f, TextAlignmentOptions.Left, -_barLeft + 58f, y, 80f, 40f, UiStyle.Muted);
        _barNumber = UiStyle.Text(panel, "BarNumber", "0", 26f, TextAlignmentOptions.Right, _barLeft, y, 110f, 40f, BarInk);
        _barNumber.font = UiStyle.DisplayFont;

        var group = new GameObject("Benchmarks", typeof(RectTransform), typeof(CanvasGroup));          // the arrows and labels fade in after the points have counted up
        group.transform.SetParent(panel, false);
        UiStyle.Place((RectTransform)group.transform, 0f, 0f, 900f, 2f * top);
        _benchmarks = group.GetComponent<CanvasGroup>();
        _benchmarks.alpha = 0f;
        Transform bench = group.transform;
        for (int i = 0; i < marks.Length; i++)
        {
            float x = plan.X[i];
            float dir = plan.Above[i] ? 1f : -1f;
            float arrowY = y + dir * (BarHeight / 2f + 14f);
            Image arrow = UiStyle.Rounded(bench, "Arrow", UiStyle.Ink, x, arrowY, 22f, 19f, 1f);
            arrow.sprite = TriangleSprite();
            arrow.type = UnityEngine.UI.Image.Type.Simple;
            arrow.rectTransform.localRotation = Quaternion.Euler(0f, 0f, plan.Above[i] ? 180f : 0f);          // the arrow points at the bar
            float near = arrowY + dir * 14f;                                      // the label's edge nearest the bar, in the row-0 position
            float labelEdge = near + dir * plan.Row[i] * RowStep;
            if (plan.Row[i] == 1)
            {
                UiStyle.Rounded(bench, "Leader", new Color(1f, 1f, 1f, 0.35f), x, (arrowY + dir * 9f + labelEdge) / 2f, 2f, Mathf.Abs(labelEdge - arrowY - dir * 9f), 1f);
            }

            string text = i < labels.Length ? labels[i] : "";
            TextMeshProUGUI label = UiStyle.Text(bench, "ArrowLabel", text, 21f, plan.Above[i] ? TextAlignmentOptions.Bottom : TextAlignmentOptions.Top, x, labelEdge + dir * 28f, plan.Row[i] == 1 ? 220f : 200f, 56f, UiStyle.Ink);
            label.textWrappingMode = TextWrappingModes.Normal;
            label.lineSpacing = -12f;
        }

        // the hint line, under the labels (SessionConfig.scoreHint; empty at this stage): its space is kept so a text can come without moving the rest
        string hint = config.ScoreHint;
        TextMeshProUGUI hintText = UiStyle.Text(panel, "Hint", UiStyle.Chips(hint ?? ""), 26f, TextAlignmentOptions.Center, 0f, top - plan.RuleFromTop + 34f, 780f, 44f, UiStyle.Muted);
        hintText.richText = true;
        SetBar(0f);
    }

    private static readonly Color BarInk = new Color(0.10f, 0.11f, 0.14f);

    private static Sprite _triangle;

    // A white triangle pointing up (the benchmark arrows).
    private static Sprite TriangleSprite()
    {
        if (_triangle != null)
        {
            return _triangle;
        }

        const int size = 64;
        var texture = new Texture2D(size, size, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
        var pixels = new Color32[size * size];
        for (int y = 0; y < size; y++)
        {
            for (int x = 0; x < size; x++)
            {
                float u = (x + 0.5f) / size, v = (y + 0.5f) / size;
                float inside = (1f - v) - Mathf.Abs(2f * u - 1f);                // > 0 inside the triangle whose apex is at the top
                pixels[y * size + x] = new Color32(255, 255, 255, (byte)Mathf.RoundToInt(Mathf.Clamp01(inside * size * 0.3f) * 255f));
            }
        }

        texture.SetPixels32(pixels);
        texture.Apply();
        _triangle = Sprite.Create(texture, new Rect(0f, 0f, size, size), new Vector2(0.5f, 0.5f), 100f);
        return _triangle;
    }

    private void SetBar(float fraction)
    {
        if (_barFill == null)
        {
            return;
        }

        float width = _barWidth * _barFraction * fraction;
        float drawn = Mathf.Max(width, BarHeight);
        _barFill.gameObject.SetActive(width > BarHeight * 0.5f);
        _barFill.sizeDelta = new Vector2(drawn, BarHeight);
        _barFill.anchoredPosition = new Vector2(_barLeft + drawn / 2f, _barY);
        bool inside = drawn >= 96f;                       // the number fits inside the fill's end; a short fill has it just outside, in the fill's colour
        _barNumber.alignment = inside ? TextAlignmentOptions.Right : TextAlignmentOptions.Left;
        _barNumber.color = inside ? BarInk : UiStyle.PointsHighlight;
        _barNumber.rectTransform.anchoredPosition = new Vector2(inside ? _barLeft + drawn - 14f - 55f : _barLeft + drawn + 10f + 55f, _barY);
        _barNumber.text = $"{(_foraging + _selectionPoints) * fraction:F0}";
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

    // The foraging points, the selection points and the total count up together from zero (ease-out); the total punches when they land.
    private IEnumerator CountUp()
    {
        const float delay = 0.8f, seconds = 1.4f;
        yield return new WaitForSecondsRealtime(delay);
        float elapsed = 0f;
        while (elapsed < seconds)
        {
            elapsed += Time.unscaledDeltaTime;
            float t = Mathf.Clamp01(elapsed / seconds);
            float eased = 1f - (1f - t) * (1f - t) * (1f - t);
            SetNumbers(eased);
            yield return null;
        }

        SetNumbers(1f);
        RectTransform rect = _total.rectTransform;
        for (float e = 0f; e < 0.25f; e += Time.unscaledDeltaTime)
        {
            rect.localScale = Vector3.one * Mathf.Lerp(1.12f, 1f, e / 0.25f);
            yield return null;
        }

        rect.localScale = Vector3.one;
        if (_benchmarks != null)
        {
            yield return new WaitForSecondsRealtime(0.25f);
            for (float e = 0f; e < 0.6f; e += Time.unscaledDeltaTime)
            {
                _benchmarks.alpha = Mathf.SmoothStep(0f, 1f, e / 0.6f);
                yield return null;
            }

            _benchmarks.alpha = 1f;
        }
    }

    private string MoneyText(float points)
    {
        return $"= ${points * _moneyPer100 / 100f:F2}";
    }

    private void SetNumbers(float fraction)
    {
        _foragingText.text = $"{_foraging * fraction:F0}";
        _selection.text = $"{_selectionPoints * fraction:F0}";
        _total.text = $"{(_foraging + _selectionPoints) * fraction:F0}";
        if (_money != null)
        {
            _money.text = MoneyText((_foraging + _selectionPoints) * fraction);
        }

        SetBar(fraction);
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
