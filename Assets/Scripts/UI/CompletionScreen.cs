using System;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;

// The screen at the end of an experiment, and when a finished one is opened from the menu: its title, the points earned (for an experiment that counts), the
// completion code (while it is still to be entered on Prolific), a note, an optional box for free-text feedback and the way back to the menu.
// It only collects the feedback text: the caller sends it and reports back through SetStatus. The mouse is released for it (PointerLockGuard.Suspended).
public class CompletionScreen : MonoBehaviour
{
    public const int MaxLength = 5000;       // the server's limit (supabase/functions/_shared/handlers.ts)

    private TMP_InputField _input;
    private Button _send;
    private TextMeshProUGUI _status;
    private Action<string> _onSend;

    public static CompletionScreen Show(string title, float? points, string code, bool showCode, string note, Action<string> onSend, Action onMenu)
    {
        Canvas canvas = UiStyle.Canvas("CompletionScreen", null, 5500);
        canvas.gameObject.AddComponent<GraphicRaycaster>();
        if (FindAnyObjectByType<EventSystem>() == null)
        {
            new GameObject("EventSystem", typeof(EventSystem), typeof(InputSystemUIInputModule));
        }

        PointerLockGuard.Suspended = true;
        var screen = canvas.gameObject.AddComponent<CompletionScreen>();
        screen.Build(title, points, code, showCode, note, onSend, onMenu);
        return screen;
    }

    public void SetStatus(string text, bool sending)
    {
        _status.text = text;
        _send.interactable = !sending;
    }

    private void Build(string title, float? points, string code, bool showCode, string note, Action<string> onSend, Action onMenu)
    {
        _onSend = onSend;
        UiStyle.Backdrop(transform);
        Transform panel = UiStyle.Rounded(transform, "Panel", UiStyle.Glass, 0f, 0f, 1300f, 840f, UiStyle.PanelRadius).transform;
        UiStyle.Eyebrow(panel, "Experiment complete", 0f, 342f, 1180f);
        UiStyle.Text(panel, "Title", title, 60f, TextAlignmentOptions.Left, 0f, 270f, 1180f, 80f);

        float codeX = points.HasValue ? 300f : 0f;
        if (points.HasValue)
        {
            UiStyle.Text(panel, "PointsLabel", "Points earned", UiStyle.Small, TextAlignmentOptions.Left, -300f, 178f, 560f, 36f, UiStyle.Muted);
            UiStyle.Text(panel, "Points", $"{points.Value:F0}", 76f, TextAlignmentOptions.Left, -300f, 110f, 560f, 90f);
        }

        bool noCode = showCode && string.IsNullOrEmpty(code);                  // withheld: the server could not confirm that everything was saved
        if (showCode)                                                          // a practice experiment has no code to show
        {
            UiStyle.Text(panel, "CodeLabel", "Your completion code", UiStyle.Small, TextAlignmentOptions.Left, codeX, 178f, 560f, 36f, UiStyle.Muted);
            Image codeBox = UiStyle.Rounded(panel, "CodeBox", UiStyle.FieldGlass, codeX - 70f, 112f, 420f, 88f, 18f);
            var codeArea = new GameObject("Text Area", typeof(RectTransform), typeof(RectMask2D));
            codeArea.transform.SetParent(codeBox.transform, false);
            var codeAreaRect = codeArea.GetComponent<RectTransform>();
            UiStyle.SetAnchors(codeAreaRect, Vector2.zero, Vector2.one, new Vector2(14f, 4f), new Vector2(-14f, -4f));
            TextMeshProUGUI codeText = UiStyle.Label(codeArea.transform, "Code", noCode ? "Not available" : code, 48f, TextAlignmentOptions.Center, Vector2.zero, Vector2.one);
            codeText.characterSpacing = 3f;
            codeText.enableAutoSizing = true;                                    // a long code shrinks to fit its box
            codeText.fontSizeMin = 22f;
            codeText.fontSizeMax = 48f;
            codeText.textWrappingMode = TextWrappingModes.NoWrap;
            // a read-only field, so the code can be selected (a click selects all of it) and copied with the keyboard
            var codeField = codeBox.gameObject.AddComponent<TMP_InputField>();
            codeField.textViewport = codeAreaRect;
            codeField.textComponent = codeText;
            codeField.targetGraphic = codeBox;
            codeField.lineType = TMP_InputField.LineType.SingleLine;
            codeField.readOnly = true;
            codeField.text = codeText.text;
            UiStyle.StyleInput(codeField, codeBox);
            Button copy = UiStyle.Pill(panel, "Copy", "Copy", codeX + 215f, 112f, 130f, null, true, 68f);
            copy.interactable = !noCode;
            TextMeshProUGUI copyLabel = copy.GetComponentInChildren<TextMeshProUGUI>();
            copy.onClick.AddListener(() =>
            {
                Clipboard.Copy(code);
                copyLabel.text = "Copied";
            });
        }

        // without the code row the feedback box moves up and takes its room; a note (what to do with the code, or where the bonus comes from) goes above it
        bool hasNote = !string.IsNullOrEmpty(note);
        float promptY = showCode ? 20f : 150f, boxY = showCode ? -80f : -10f, boxHeight = showCode ? 150f : 270f;
        if (hasNote)
        {
            float noteY = showCode ? 52f : 172f;
            TextMeshProUGUI noteText = UiStyle.Text(panel, "Note", note, UiStyle.Small, TextAlignmentOptions.TopLeft, 0f, noteY, 1180f, 60f, UiStyle.Ink);
            noteText.textWrappingMode = TextWrappingModes.Normal;
            promptY = showCode ? -24f : 100f;
            boxY = showCode ? -104f : -40f;
            boxHeight = showCode ? 110f : 210f;
        }

        UiStyle.Text(panel, "Prompt", "Optional: tell us what you thought of the game", UiStyle.Small, TextAlignmentOptions.Left, 0f, promptY, 1180f, 36f, UiStyle.Muted);
        Image box = UiStyle.Rounded(panel, "Box", UiStyle.FieldGlass, 0f, boxY, 1180f, boxHeight, 16f);
        var area = new GameObject("Text Area", typeof(RectTransform), typeof(RectMask2D));
        area.transform.SetParent(box.transform, false);
        var areaRect = area.GetComponent<RectTransform>();
        UiStyle.SetAnchors(areaRect, Vector2.zero, Vector2.one, new Vector2(24f, 14f), new Vector2(-24f, -14f));
        TextMeshProUGUI shown = UiStyle.Label(area.transform, "Text", "", UiStyle.Small + 4f, TextAlignmentOptions.TopLeft, Vector2.zero, Vector2.one);
        _input = box.gameObject.AddComponent<TMP_InputField>();
        _input.textViewport = areaRect;
        _input.textComponent = shown;
        _input.targetGraphic = box;
        _input.lineType = TMP_InputField.LineType.MultiLineNewline;
        _input.characterLimit = MaxLength;
        UiStyle.StyleInput(_input, box);

        _status = UiStyle.Text(panel, "Status", noCode ? "Please contact the researcher." : "", UiStyle.Small, TextAlignmentOptions.Left, -290f, -196f, 600f, 36f, UiStyle.Muted);

        // buttons from the right edge inwards
        float right = 594f;
        Button Add(string name, string caption, float width, bool ghost, UnityEngine.Events.UnityAction click)
        {
            Button button = UiStyle.Pill(panel, name, caption, right - width / 2f, -300f, width, click, ghost, 68f);
            right -= width + 20f;
            return button;
        }

        Add("Menu", "Back to the menu", 300f, false, () => onMenu());
        _send = Add("Send", "Send feedback", 270f, true, Send);
        _input.ActivateInputField();
    }

    private void Send()
    {
        string text = _input.text.Trim();
        if (text.Length == 0)
        {
            SetStatus("Type something first.", false);
            return;
        }

        SetStatus("Sending...", true);
        _onSend(text);
    }
}
