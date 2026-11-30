using System;
using System.Text.RegularExpressions;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;

// What a participant agreed to: the consent text's version line, the name they typed, and when (their clock, UTC, ISO 8601).
[Serializable]
public class ConsentRecord
{
    public string version;
    public string signature;
    public string at;
}

// The opening screens of an online build, both built at runtime like the other overlays. The ID screen asks for the participant's Prolific ID (filled in
// and locked when the page address carries one) or name; the server then says whether it holds a consent of the current version for that ID. If not, the
// consent screen shows the text (StreamingAssets/consent.txt: a first line "version: <id>", then the title and the text) and asks for a typed signature,
// which counts as agreement. A returning participant who has signed this version is not asked again.
public class ConsentScreen : MonoBehaviour
{
    public const string File = "consent.txt";

    // Mirror of PID in supabase/functions/_shared/handlers.ts.
    private static readonly Regex IdPattern = new Regex("^[A-Za-z0-9_-]{1,64}$");

    public bool Done { get; private set; }
    public string ParticipantId { get; private set; }
    public ConsentRecord Consent { get; private set; }

    private TMP_InputField _id;
    private TMP_InputField _signature;
    private Button _continue;
    private TextMeshProUGUI _problem;
    private string _version = "unversioned";

    // The version line of the consent text ("unversioned" when the file has none or is missing).
    public static string ReadVersion()
    {
        ParseText(out string version, out _, out _);
        return version;
    }

    public static ConsentScreen ShowId(string presetId, string problem = null)
    {
        ConsentScreen screen = Create();
        screen.BuildId(presetId, problem);
        return screen;
    }

    public static ConsentScreen ShowConsent()
    {
        ConsentScreen screen = Create();
        screen.BuildConsent();
        return screen;
    }

    // The consent text again, for a participant who has already signed it (from the menu): nothing to sign, one button back.
    public static ConsentScreen ShowView(bool signed)
    {
        ConsentScreen screen = Create();
        screen.BuildView(signed);
        return screen;
    }

    private static ConsentScreen Create()
    {
        Canvas canvas = UiStyle.Canvas("ConsentScreen", null, 6000);
        canvas.gameObject.AddComponent<GraphicRaycaster>();
        if (FindAnyObjectByType<EventSystem>() == null)
        {
            new GameObject("EventSystem", typeof(EventSystem), typeof(InputSystemUIInputModule));
        }

        return canvas.gameObject.AddComponent<ConsentScreen>();
    }

    private static void ParseText(out string version, out string title, out string body)
    {
        version = "unversioned";
        title = "Consent to participate";
        body = "Consent text not found (StreamingAssets/" + File + ").";
        if (!StreamingData.Exists(File))
        {
            return;
        }

        string[] lines = StreamingData.ReadText(File).Replace("\r", "").Split('\n');
        int first = 0;
        if (lines.Length > 0 && lines[0].StartsWith("version:", StringComparison.OrdinalIgnoreCase))
        {
            version = lines[0].Substring(8).Trim();
            first = 1;
        }

        if (lines.Length > first + 1)
        {
            title = lines[first].Trim();
            body = string.Join("\n", lines, first + 1, lines.Length - first - 1).Trim();
        }
    }

    private void BuildId(string presetId, string problem)
    {
        UiStyle.Backdrop(transform);
        Transform panel = UiStyle.Rounded(transform, "Panel", UiStyle.Glass, 0f, 0f, 820f, 782f, UiStyle.PanelRadius).transform;
        UiStyle.Eyebrow(panel, "Welcome", 0f, 323f, 708f);
        UiStyle.Text(panel, "Title", "Foraging study", UiStyle.Title, TextAlignmentOptions.Left, 0f, 247f, 708f, 90f);

        bool locked = !string.IsNullOrEmpty(presetId) && IdPattern.IsMatch(presetId);   // a malformed ID from the address can be corrected
        UiStyle.Text(panel, "IdLabel", locked ? "Your Prolific ID" : "Prolific ID or participant ID", UiStyle.Small, TextAlignmentOptions.Left, 0f, 157f, 708f, 36f, UiStyle.Muted);
        _id = Field(panel, "IdField", presetId ?? "", 0f, 93f, 708f, 88f);
        _id.characterLimit = 64;
        _id.interactable = !locked;
        _problem = UiStyle.Text(panel, "Problem", problem ?? "", UiStyle.Small, TextAlignmentOptions.Left, 0f, 25f, 708f, 36f, new Color(0.95f, 0.55f, 0.45f));
        Requirement(panel, "Headphones", -62f, "This game has sound. Please use headphones.", box => Icon(box, "HeadphonesIcon", "headphones", 0f, 56f));
        Requirement(panel, "Keyboard", -158f, "Please use a computer with a keyboard and mouse.", box =>
        {
            Keys(box, -32f);
            Icon(box, "MouseIcon", "mouse", 48f, 48f);
        });
        _continue = UiStyle.Pill(panel, "Continue", "Continue", 0f, -313f, 708f, AcceptId);
        _id.onValueChanged.AddListener(_ => RefreshId());
        RefreshId(problem);
        _id.ActivateInputField();
    }

    // A note under the ID field: a picture on a rounded plate at the left (`draw` fills the plate) and the text beside it.
    private static void Requirement(Transform panel, string name, float y, string text, System.Action<Transform> draw)
    {
        Image plate = UiStyle.Rounded(panel, name + "Plate", UiStyle.Field, -274f, y, 160f, 80f, 20f);
        draw(plate.transform);
        UiStyle.Text(panel, name + "Text", text, UiStyle.Small, TextAlignmentOptions.Left, 90f, y, 528f, 80f, UiStyle.Ink).textWrappingMode = TextWrappingModes.Normal;
    }

    // One of the icons in Resources/Icons (Tabler outline icons, MIT licence; white on transparent), `size` reference pixels square.
    private static void Icon(Transform parent, string name, string resource, float x, float size)
    {
        Texture2D texture = Resources.Load<Texture2D>("Icons/" + resource);
        if (texture == null)
        {
            return;
        }

        var go = new GameObject(name, typeof(RectTransform), typeof(Image));
        go.transform.SetParent(parent, false);
        UiStyle.Place(go.GetComponent<RectTransform>(), x, 0f, size, size);
        var image = go.GetComponent<Image>();
        image.sprite = Sprite.Create(texture, new Rect(0f, 0f, texture.width, texture.height), new Vector2(0.5f, 0.5f), 100f);
        image.color = UiStyle.Ink;
        image.raycastTarget = false;
    }

    // The W A S D keys as an inverted T of small outlined caps, centred at `x` on the plate.
    private static void Keys(Transform plate, float x)
    {
        const float cap = 26f, gap = 3f;
        string[] letters = { "W", "A", "S", "D" };
        float[,] at = { { 0f, 1f }, { -1f, 0f }, { 0f, 0f }, { 1f, 0f } };        // column, row (row 1 = the top one)
        for (int i = 0; i < letters.Length; i++)
        {
            float cx = x + at[i, 0] * (cap + gap), cy = (at[i, 1] - 0.5f) * (cap + gap);
            UiStyle.Rounded(plate, "Key" + letters[i] + "Edge", UiStyle.Muted, cx, cy, cap, cap, 6f);
            UiStyle.Rounded(plate, "Key" + letters[i], UiStyle.Field, cx, cy, cap - 3f, cap - 3f, 5f);
            UiStyle.Text(plate, "Key" + letters[i] + "Letter", letters[i], 18f, TextAlignmentOptions.Center, cx, cy, cap, cap, UiStyle.Ink);
        }
    }

    private void RefreshId(string keepProblem = null)
    {
        string id = _id.text.Trim();
        bool idOk = IdPattern.IsMatch(id);
        if (keepProblem == null)
        {
            _problem.text = id.Length > 0 && !idOk ? "The ID may contain only letters, digits, - and _." : "";
        }

        _continue.interactable = idOk;
    }

    // Enter continues from the welcome screen (the ID field may have focus; a typed Enter does not add a line to a one-line field).
    private void Update()
    {
        if (_id != null && !Done && _continue != null && _continue.interactable && Keyboard.current != null &&
            (Keyboard.current.enterKey.wasPressedThisFrame || Keyboard.current.numpadEnterKey.wasPressedThisFrame))
        {
            AcceptId();
        }
    }

    private void AcceptId()
    {
        ParticipantId = _id.text.Trim();
        Done = true;
        Destroy(gameObject);
    }

    private void BuildConsent()
    {
        ParseText(out _version, out string title, out string body);
        UiStyle.Backdrop(transform);
        Transform panel = UiStyle.Rounded(transform, "Panel", UiStyle.Glass, 0f, 0f, 1340f, 900f, UiStyle.PanelRadius).transform;
        UiStyle.Eyebrow(panel, "Consent", 0f, 376f, 1228f);
        UiStyle.Text(panel, "Title", title, 60f, TextAlignmentOptions.Left, 0f, 306f, 1228f, 80f);
        BuildScroll(panel, body, 0f, 24f, 1228f, 410f);
        UiStyle.Text(panel, "SignatureLabel", "Type your full name to sign. This means you have read this form and agree to take part.", UiStyle.Small, TextAlignmentOptions.Left,
            0f, -218f, 1228f, 36f, UiStyle.Muted);
        _signature = Field(panel, "SignatureField", "", -174f, -286f, 880f, 88f);
        _signature.characterLimit = 120;
        _continue = UiStyle.Pill(panel, "Continue", "Continue", 464f, -286f, 300f, AcceptConsent);
        _signature.onValueChanged.AddListener(_ => _continue.interactable = _signature.text.Trim().Length >= 2);
        _continue.interactable = false;
        _signature.ActivateInputField();
    }

    private void BuildView(bool signed)
    {
        ParseText(out _, out string title, out string body);
        UiStyle.Backdrop(transform);
        Transform panel = UiStyle.Rounded(transform, "Panel", UiStyle.Glass, 0f, 0f, 1340f, 900f, UiStyle.PanelRadius).transform;
        UiStyle.Eyebrow(panel, "Consent", 0f, 376f, 1228f);
        UiStyle.Text(panel, "Title", title, 60f, TextAlignmentOptions.Left, 0f, 306f, 1228f, 80f);
        BuildScroll(panel, body, 0f, -10f, 1228f, 520f);
        if (signed)
        {
            UiStyle.Text(panel, "Signed", "You signed this form when you started.", UiStyle.Small, TextAlignmentOptions.Left, -312f, -358f, 600f, 36f, UiStyle.Muted);
        }

        UiStyle.Pill(panel, "Back", "Back to the menu", 414f, -358f, 400f, () =>
        {
            Done = true;
            Destroy(gameObject);
        });
    }

    private void AcceptConsent()
    {
        Consent = new ConsentRecord { version = _version, signature = _signature.text.Trim(), at = DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ", System.Globalization.CultureInfo.InvariantCulture) };
        Done = true;
        Destroy(gameObject);
    }

    public static void BuildScroll(Transform parent, string body, float x, float y, float w, float h)
    {
        GameObject view = UiStyle.Rounded(parent, "ConsentText", UiStyle.FieldGlass, x, y, w, h, 16f).gameObject;
        view.AddComponent<RectMask2D>();
        var scroll = view.AddComponent<ScrollRect>();
        scroll.horizontal = false;
        scroll.movementType = ScrollRect.MovementType.Clamped;
        scroll.scrollSensitivity = 40f;

        var content = new GameObject("Content", typeof(RectTransform), typeof(ContentSizeFitter));
        content.transform.SetParent(view.transform, false);
        var rect = content.GetComponent<RectTransform>();
        rect.anchorMin = new Vector2(0f, 1f);
        rect.anchorMax = new Vector2(1f, 1f);
        rect.pivot = new Vector2(0.5f, 1f);
        rect.offsetMin = new Vector2(32f, 0f);
        rect.offsetMax = new Vector2(-32f, 0f);
        content.GetComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;
        var text = content.AddComponent<TextMeshProUGUI>();
        UiStyle.Apply(text, 32f);
        text.color = UiStyle.Ink;
        text.lineSpacing = 12f;
        text.text = body;
        text.margin = new Vector4(0f, 22f, 0f, 22f);
        scroll.content = rect;
        scroll.viewport = view.GetComponent<RectTransform>();
    }

    private TMP_InputField Field(Transform parent, string name, string text, float x, float y, float w, float h)
    {
        Image background = UiStyle.Rounded(parent, name, UiStyle.FieldGlass, x, y, w, h, 16f);
        var area = new GameObject("Text Area", typeof(RectTransform), typeof(RectMask2D));
        area.transform.SetParent(background.transform, false);
        var areaRect = area.GetComponent<RectTransform>();
        areaRect.anchorMin = Vector2.zero;
        areaRect.anchorMax = Vector2.one;
        areaRect.offsetMin = new Vector2(28f, 6f);
        areaRect.offsetMax = new Vector2(-28f, -6f);
        TextMeshProUGUI shown = UiStyle.Label(area.transform, "Text", "", UiStyle.Body, TextAlignmentOptions.MidlineLeft, Vector2.zero, Vector2.one);
        var input = background.gameObject.AddComponent<TMP_InputField>();
        input.textViewport = areaRect;
        input.textComponent = shown;
        input.targetGraphic = background;
        input.lineType = TMP_InputField.LineType.SingleLine;
        UiStyle.StyleInput(input, background);
        input.text = text;
        return input;
    }
}
