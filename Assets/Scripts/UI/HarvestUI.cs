using System.Collections;
using UnityEngine;
using TMPro;

public class HarvestUI : MonoBehaviour
{
    public SessionConfig sessionConfig;

    [SerializeField] private Canvas canvas;
    [SerializeField] private RectTransform floatingTextPrefab;
    [SerializeField] private TextMeshProUGUI totalScoreText;

    [SerializeField] private float fruitTextDuration = 0.8f;
    [SerializeField] private float fruitTextRise = 80f;
    [Tooltip("Where +X popups appear, in canvas pixels from screen center. Fixed so a reward is always readable regardless of where the bush is on screen.")]
    [SerializeField] private Vector2 popupOffset = new Vector2(0f, 90f);
    [Tooltip("Number of side-by-side popup slots. Successive popups cycle through free slots so concurrent ones never overlap.")]
    [SerializeField] private int popupSlotCount = 5;
    [Tooltip("Horizontal gap between popup slots, in canvas pixels. Slots fan out left/right of popupOffset.")]
    [SerializeField] private float popupSlotSpacing = 120f;
    [SerializeField] private float scorePunchScale = 1.3f;
    [SerializeField] private float scorePunchDuration = 0.2f;

    [Header("Score display")]
    [SerializeField] private Vector2 scorePosition = new Vector2(-150f, -44f);
    [SerializeField] private Vector2 scorePlateSize = new Vector2(250f, 60f);
    [SerializeField] private Color plateColor = new Color(0f, 0f, 0f, 0.38f);
    [Tooltip("Seconds for the displayed score to count up to the new total.")]
    [SerializeField] private float scoreCountUpSeconds = 0.2f;
    [SerializeField] private float scoreFlashSeconds = 0.4f;

    private Coroutine _punch;
    private float _scoreTarget;
    private float _scoreShown;
    private float _flash;
    private bool[] _slotBusy;
    private int _nextSlot;

    private void OnEnable()
    {
        HarvestManager.OnFruitCollected += HandleFruitCollected;
        HarvestManager.OnScoreChanged += HandleScoreChanged;
        SelectionBreak.OnSetScored += HandleSetScored;
        HarvestManager.OnHintChanged += HandleHintChanged;
    }

    private void OnDisable()
    {
        HarvestManager.OnFruitCollected -= HandleFruitCollected;
        HarvestManager.OnScoreChanged -= HandleScoreChanged;
        SelectionBreak.OnSetScored -= HandleSetScored;
        HarvestManager.OnHintChanged -= HandleHintChanged;
    }

    private const float SealedPopupScale = 1.6f;      // the sealed "? / 100" (dense) or "+???" after a selection set, larger than a harvest popup

    private HintPill _hint;
    private UnityEngine.UI.Image _scorePlate;
    private Color _plateIdle;
    private bool _pulse;
    private static readonly Color PulseColor = new Color(1f, 0.85f, 0.2f, 1f);

    // The score pill pulses yellow (a popup about the score is on screen), as the clock does for a popup about the time; false puts the colours back.
    public void SetScorePulse(bool pulse)
    {
        _pulse = pulse;
        if (!pulse && totalScoreText != null)
        {
            totalScoreText.color = Color.white;
            if (_scorePlate != null)
            {
                _scorePlate.color = _plateIdle;
            }
        }
    }

    private void Start()
    {
        if (canvas != null)
        {
            _hint = HintPill.Create(canvas.transform, "HintPill", 140f);         // the hint is a pill (UI/HintPill.cs)
        }

        if (totalScoreText != null)
        {
            // upper right, a pill 64 from the corner (the serialized position, size and colour are the old rectangle's and no longer used)
            UiStyle.HudPlate(totalScoreText, new Vector2(-(64f + 130f), -(44f + 34f)), new Vector2(260f, 68f), 46f, new Color(0.06f, 0.067f, 0.09f, 0.55f), "ScorePlate");
            ShowScore();
            Transform plate = totalScoreText.transform.parent.Find("ScorePlate");
            _scorePlate = plate != null ? plate.GetComponent<UnityEngine.UI.Image>() : null;
            _plateIdle = _scorePlate != null ? _scorePlate.color : Color.clear;
        }
    }

    private void Update()
    {
        if (totalScoreText == null)
        {
            return;
        }

        if (!Mathf.Approximately(_scoreShown, _scoreTarget))
        {
            float speed = Mathf.Max(8f, Mathf.Abs(_scoreTarget - _scoreShown) / Mathf.Max(scoreCountUpSeconds, 0.01f));
            _scoreShown = Mathf.MoveTowards(_scoreShown, _scoreTarget, speed * Time.unscaledDeltaTime);
            ShowScore();
        }

        if (_flash > 0f)
        {
            _flash = Mathf.Max(0f, _flash - Time.unscaledDeltaTime / Mathf.Max(scoreFlashSeconds, 0.01f));
            Color flash = sessionConfig != null ? sessionConfig.PopupColor : Color.white;
            totalScoreText.color = Color.Lerp(Color.white, flash, _flash);
        }

        if (_pulse)
        {
            float k = 0.5f + 0.5f * Mathf.Sin(Time.unscaledTime * 2f * Mathf.PI * 1.2f);      // unscaled: the popup holds the game still
            totalScoreText.color = Color.Lerp(Color.white, PulseColor, k);
            if (_scorePlate != null)
            {
                _scorePlate.color = Color.Lerp(_plateIdle, new Color(PulseColor.r, PulseColor.g, PulseColor.b, 0.55f), k * 0.6f);
            }
        }
    }

    private void ShowScore()
    {
        totalScoreText.text = $"{Mathf.RoundToInt(_scoreShown)}";
    }

    private void HandleFruitCollected(float amount, Vector3 worldPos)
    {
        // A selection never shows outcomes: no +X popup.
        if (canvas == null || floatingTextPrefab == null || SelectionBreak.Active)
        {
            return;
        }

        float max = sessionConfig != null ? Mathf.Max(sessionConfig.RewardFeedbackMax, 0.0001f) : 6f;
        float scaling = sessionConfig != null ? sessionConfig.RewardSizeScaling : 0f;
        float baseScale = sessionConfig != null ? sessionConfig.PopupScale : 1.7f;
        float extraScale = sessionConfig != null ? sessionConfig.PopupExtraScale : 0f;
        Color popupColor = sessionConfig != null ? sessionConfig.PopupColor : Color.white;

        // Size and brightness follow the reward (scaled by rewardSizeScaling); hue never does.
        float t = Mathf.Clamp01(amount / max);
        float sizeMultiplier = baseScale * (1f + extraScale * scaling * t);
        float brightness = Mathf.Lerp(1f, Mathf.Lerp(0.55f, 1f, t), scaling);
        Color color = popupColor * brightness;
        color.a = 1f;

        RectTransform instance = Instantiate(floatingTextPrefab, canvas.transform);
        instance.anchorMin = instance.anchorMax = new Vector2(0.5f, 0.5f);
        instance.pivot = new Vector2(0.5f, 0.5f);
        instance.localScale = Vector3.one;
        int slot = ClaimSlot();
        instance.anchoredPosition = popupOffset + Vector2.right * SlotOffsetX(slot);

        TextMeshProUGUI tmp = instance.GetComponentInChildren<TextMeshProUGUI>();
        if (tmp != null)
        {
            tmp.text = $"+{amount:F0}";
            tmp.fontStyle = FontStyles.Bold;
            tmp.color = color;
            tmp.outlineWidth = 0.22f;
            tmp.outlineColor = new Color32(0, 0, 0, 215);
        }

        StartCoroutine(AnimatePopup(instance, sizeMultiplier, fruitTextDuration, fruitTextRise, () => ReleaseSlot(slot)));
    }

    // Slot order is a fixed cycle (centre, right, left, farther right, ...), never derived from the reward or the
    // bush, so position carries no information. Busy slots are skipped, so non-overlap holds for any cadence.
    private float SlotOffsetX(int slot)
    {
        int rank = (slot + 1) / 2;
        return (slot % 2 == 1 ? rank : -rank) * popupSlotSpacing;
    }

    private int ClaimSlot()
    {
        int count = Mathf.Max(popupSlotCount, 1);
        if (_slotBusy == null || _slotBusy.Length != count)
        {
            _slotBusy = new bool[count];
            _nextSlot = 0;
        }

        // All busy (popups outlast the slot pool): reuse the next slot in the cycle anyway.
        int slot = _nextSlot;
        for (int i = 0; i < count; i++)
        {
            int candidate = (_nextSlot + i) % count;
            if (!_slotBusy[candidate])
            {
                slot = candidate;
                break;
            }
        }

        _slotBusy[slot] = true;
        _nextSlot = (slot + 1) % count;
        return slot;
    }

    private void HandleScoreChanged(float runningTotal)
    {
        if (SelectionBreak.Active)
        {
            return;     // a selection moves no score
        }

        _scoreTarget = runningTotal;
        _flash = 1f;

        if (totalScoreText == null)
        {
            return;
        }

        if (_punch != null)
        {
            StopCoroutine(_punch);
        }

        _punch = StartCoroutine(PunchScore());
    }

    // A selection set was scored: the harvest popup's motion with a sealed "+???" (the amount is shown only on the end screen), and the score plate punches, the same
    // whatever the set earned.
    private void HandleSetScored()
    {
        if (canvas == null || floatingTextPrefab == null)
        {
            return;
        }

        float baseScale = (sessionConfig != null ? sessionConfig.PopupScale : 1.7f) * SealedPopupScale;
        Color color = sessionConfig != null ? sessionConfig.PopupColor : Color.white;
        color.a = 1f;
        RectTransform instance = Instantiate(floatingTextPrefab, canvas.transform);
        instance.anchorMin = instance.anchorMax = new Vector2(0.5f, 0.5f);
        instance.pivot = new Vector2(0.5f, 0.5f);
        instance.localScale = Vector3.one;
        instance.anchoredPosition = popupOffset;                // always in the centre and one size: it carries no information (no slot)
        TextMeshProUGUI tmp = instance.GetComponentInChildren<TextMeshProUGUI>();
        if (tmp != null)
        {
            tmp.text = sessionConfig != null && sessionConfig.SelectionDesign == "dense" ? $"? / {(SelectionBreak.SealedMax > 0f ? SelectionBreak.SealedMax : sessionConfig.SelectionTopKPoints):0}" : "+???";
            tmp.fontStyle = FontStyles.Bold;
            tmp.font = UiStyle.DisplayFont;
            tmp.color = color;
            tmp.outlineWidth = 0.3f;
            tmp.outlineColor = new Color32(0, 0, 0, 215);
        }

        StartCoroutine(AnimatePopup(instance, baseScale, fruitTextDuration * 1.5f, fruitTextRise));
        if (totalScoreText != null)
        {
            if (_punch != null)
            {
                StopCoroutine(_punch);
            }

            _punch = StartCoroutine(PunchScore());
        }
    }

    private void HandleHintChanged(HarvestHint hint)
    {
        if (_hint == null)
        {
            return;
        }

        switch (hint)
        {
            case HarvestHint.Paused:
                _hint.Show("Look toward the bush to keep harvesting");
                break;
            default:
                _hint.Hide();
                break;
        }
    }

    private IEnumerator PunchScore()
    {
        RectTransform rect = totalScoreText.rectTransform;
        float elapsed = 0f;
        while (elapsed < scorePunchDuration)
        {
            elapsed += Time.deltaTime;
            float t = Mathf.Clamp01(elapsed / scorePunchDuration);
            rect.localScale = Vector3.one * Mathf.Lerp(scorePunchScale, 1f, t);
            yield return null;
        }

        rect.localScale = Vector3.one;
        _punch = null;
    }

    private static float EaseOutBack(float x)
    {
        const float c1 = 1.70158f;
        const float c3 = c1 + 1f;
        float u = x - 1f;
        return 1f + c3 * u * u * u + c1 * u * u;
    }

    // Pop in with an overshoot and a small wobble while rising, linger, then fade out. The whole popup (text and
    // outline) fades through a CanvasGroup.
    private IEnumerator AnimatePopup(RectTransform rect, float sizeMultiplier, float duration, float risePixels, System.Action onDone = null)
    {
        var group = rect.gameObject.AddComponent<CanvasGroup>();
        group.alpha = 0f;
        float elapsed = 0f;
        Vector2 startPos = rect.anchoredPosition;
        Vector2 risePos = startPos + Vector2.up * risePixels;
        duration = Mathf.Max(duration, 0.0001f);

        while (elapsed < duration)
        {
            elapsed += Time.deltaTime;
            float t = Mathf.Clamp01(elapsed / duration);

            float rise = Mathf.Clamp01(t / 0.3f);
            rect.anchoredPosition = Vector2.Lerp(startPos, risePos, 1f - (1f - rise) * (1f - rise));

            float pop = Mathf.Clamp01(t / 0.2f);
            rect.localScale = Vector3.one * sizeMultiplier * Mathf.LerpUnclamped(0.4f, 1f, EaseOutBack(pop));
            float wobble = Mathf.Sin(t * 40f) * 6f * (1f - Mathf.Clamp01(t / 0.45f));
            rect.localRotation = Quaternion.Euler(0f, 0f, wobble);

            group.alpha = t < 0.7f ? Mathf.Clamp01(t / 0.1f) : 1f - (t - 0.7f) / 0.3f;
            yield return null;
        }

        onDone?.Invoke();
        Destroy(rect.gameObject);
    }

    private void ReleaseSlot(int slot)
    {
        if (_slotBusy != null && slot < _slotBusy.Length)
        {
            _slotBusy[slot] = false;
        }
    }
}
