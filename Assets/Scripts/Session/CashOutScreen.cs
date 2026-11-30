using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;

// The page the menu's Cash out opens (docs/DECISIONS.md, "Prolific: one shared code, the bonus at cash out"): what cashing out means, and two buttons. Confirmed
// is true when the participant chose "Yes, cash out"; the caller then tells the server. The mouse is released for it (PointerLockGuard.Suspended).
public class CashOutScreen : MonoBehaviour
{
    public bool Done { get; private set; }
    public bool Confirmed { get; private set; }

    public static CashOutScreen Show()
    {
        Canvas canvas = UiStyle.Canvas("CashOutScreen", null, 6500);
        canvas.gameObject.AddComponent<GraphicRaycaster>();
        if (FindAnyObjectByType<EventSystem>() == null)
        {
            new GameObject("EventSystem", typeof(EventSystem), typeof(InputSystemUIInputModule));
        }

        PointerLockGuard.Suspended = true;
        var screen = canvas.gameObject.AddComponent<CashOutScreen>();
        screen.Build();
        return screen;
    }

    private void Build()
    {
        UiStyle.Backdrop(transform);
        Transform panel = UiStyle.Rounded(transform, "Panel", UiStyle.Glass, 0f, 0f, 1100f, 520f, UiStyle.PanelRadius).transform;
        UiStyle.Text(panel, "Title", "Cash out", 60f, TextAlignmentOptions.Left, 0f, 170f, 980f, 80f).font = UiStyle.DisplayFont;
        TextMeshProUGUI body = UiStyle.Text(panel, "Body",
            "After cashing out you cannot play more studies. A study you have started but not finished will not count. We pay bonuses by hand, so please allow a few days.",
            UiStyle.Small + 2f, TextAlignmentOptions.TopLeft, 0f, 30f, 980f, 190f, UiStyle.Ink);
        body.textWrappingMode = TextWrappingModes.Normal;
        UiStyle.Pill(panel, "Yes", "Yes, cash out", 396f, -180f, 280f, () => Finish(true), false, 68f);
        UiStyle.Pill(panel, "No", "Not yet", 96f, -180f, 280f, () => Finish(false), true, 68f);
    }

    private void Finish(bool confirmed)
    {
        Confirmed = confirmed;
        Done = true;
        Destroy(gameObject);
    }
}
