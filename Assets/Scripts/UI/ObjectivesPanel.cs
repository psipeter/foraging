using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

// The tutorial's Objectives column (left side, under the clock): one list of boxes with a line of text each. TutorialHints adds an objective when a hint marked `!objective` is dismissed
// and checks off every open one when a hint marked `!objective` or `!complete` is shown (the hint fired because the participant did what the objectives asked). A checked objective stays: a green
// check in its box and its text slightly grayed. Built in code like the other screens; hidden until the first objective and at the session's end (it stays up through a selection).
public class ObjectivesPanel : MonoBehaviour
{
    private const int SortingOrder = 60;                         // above the HUD and the controls reminder (50), below every popup
    private const float Width = 400f, BoxSize = 30f, TextSize = 23f, Gap = 14f;
    private static readonly Color DoneGreen = new Color(0.47f, 0.84f, 0.63f);

    private class Row
    {
        public Image box;
        public GameObject check;
        public TextMeshProUGUI text;
        public bool done;
    }

    private readonly List<Row> _rows = new List<Row>();
    private Canvas _canvas;
    private RectTransform _list;
    private SunController _sun;

    public int Count => _rows.Count;

    public static ObjectivesPanel Create(SunController sun)
    {
        var go = new GameObject("ObjectivesPanel");
        var panel = go.AddComponent<ObjectivesPanel>();
        panel._sun = sun;
        panel.Build();
        return panel;
    }

    private void Build()
    {
        _canvas = UiStyle.Canvas("Objectives", transform, SortingOrder);
        var plate = UiStyle.Rounded(_canvas.transform, "ObjectivesPlate", new Color(0.06f, 0.067f, 0.09f, 0.55f), 0f, 0f, Width, 100f, 26f);
        RectTransform rect = plate.rectTransform;
        rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0f, 1f);       // top left, under the clock (a pill 64 from the corner, 68 tall)
        rect.anchoredPosition = new Vector2(64f, -(44f + 68f + 28f));
        var layout = plate.gameObject.AddComponent<VerticalLayoutGroup>();
        layout.padding = new RectOffset(26, 26, 22, 24);
        layout.spacing = Gap;
        layout.childControlWidth = layout.childControlHeight = true;
        layout.childForceExpandWidth = true;
        layout.childForceExpandHeight = false;
        plate.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;
        _list = rect;

        TextMeshProUGUI header = UiStyle.Eyebrow(rect, "Objectives", 0f, 0f, Width);
        header.gameObject.AddComponent<LayoutElement>().preferredHeight = 30f;
        _canvas.enabled = false;
    }

    // A new, unchecked objective at the end of the list.
    public void Add(string text)
    {
        var row = new GameObject("Objective", typeof(RectTransform), typeof(HorizontalLayoutGroup));
        row.transform.SetParent(_list, false);
        var h = row.GetComponent<HorizontalLayoutGroup>();
        h.spacing = 16f;
        h.childAlignment = TextAnchor.UpperLeft;
        h.childControlWidth = h.childControlHeight = true;
        h.childForceExpandWidth = false;
        h.childForceExpandHeight = false;

        Image box = UiStyle.Rounded(row.transform, "Box", new Color(1f, 1f, 1f, 0.14f), 0f, 0f, BoxSize, BoxSize, 8f);
        var boxLayout = box.gameObject.AddComponent<LayoutElement>();
        boxLayout.minWidth = boxLayout.preferredWidth = BoxSize;
        boxLayout.minHeight = boxLayout.preferredHeight = BoxSize;
        GameObject check = BuildCheck(box.transform);
        check.SetActive(false);

        TextMeshProUGUI label = UiStyle.Label(row.transform, "Text", text, TextSize, TextAlignmentOptions.TopLeft, Vector2.zero, Vector2.one);
        label.textWrappingMode = TextWrappingModes.Normal;
        label.richText = true;
        label.GetComponent<RectTransform>().sizeDelta = new Vector2(Width - 52f - BoxSize - 16f, 0f);
        label.gameObject.AddComponent<LayoutElement>().flexibleWidth = 1f;

        _rows.Add(new Row { box = box, check = check, text = label });
    }

    // Changes the text of the newest open objective (the objective is reworded, not completed); with `from` given, only when that is its text. False when nothing was changed.
    public bool ReplaceOpen(string text, string from = null)
    {
        for (int i = _rows.Count - 1; i >= 0; i--)
        {
            if (!_rows[i].done)
            {
                if (from != null && _rows[i].text.text != from)
                {
                    return false;
                }

                _rows[i].text.text = text;
                return true;
            }
        }

        return false;
    }

    // Checks off every open objective.
    public void CompleteAll()
    {
        foreach (Row row in _rows)
        {
            if (row.done)
            {
                continue;
            }

            row.done = true;
            row.box.color = DoneGreen;
            row.check.SetActive(true);
            row.text.color = new Color(UiStyle.Ink.r, UiStyle.Ink.g, UiStyle.Ink.b, 0.55f);
        }
    }

    // A check mark drawn from two bars (the typeface has no check glyph).
    private static GameObject BuildCheck(Transform box)
    {
        var root = new GameObject("Check", typeof(RectTransform));
        root.transform.SetParent(box, false);
        UiStyle.Place(root.GetComponent<RectTransform>(), 0f, 0f, BoxSize, BoxSize);
        Color ink = new Color(0.06f, 0.067f, 0.09f, 1f);
        Image shortArm = UiStyle.Rounded(root.transform, "Short", ink, -5.5f, -3f, 11f, 4.5f, 2f);
        shortArm.rectTransform.localRotation = Quaternion.Euler(0f, 0f, -45f);
        Image longArm = UiStyle.Rounded(root.transform, "Long", ink, 3.5f, 0f, 20f, 4.5f, 2f);
        longArm.rectTransform.localRotation = Quaternion.Euler(0f, 0f, 45f);
        return root;
    }

    private void Update()
    {
        bool hidden = _rows.Count == 0 || (_sun != null && _sun.SessionComplete);          // (it stays up through a selection: the tutorial's selection objective)
        if (_canvas != null && _canvas.enabled == hidden)
        {
            _canvas.enabled = !hidden;
        }
    }
}
