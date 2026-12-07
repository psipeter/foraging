using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;

// The experiment menu, shown by the Boot scene after the login and again whenever the participant comes back from an experiment: one row per
// experiment on one line: its name, its length (sessions and minutes, or the progress and the time left), its prerequisite (the experiments to finish first) and a button
// (Start, Continue, or View for a finished one); the ones whose prerequisites are not finished are locked. Near the bottom of the screen, a button opens
// the consent form again: it ends the menu with a ChosenCode that is not an experiment (ConsentCode) and the caller shows the page and the menu again.
// A reduced run (RunModes) shows its own lengths.
// Built at runtime like the other overlays. Without a data server (the Editor, a lab build) every experiment of the catalog is offered.
public class MenuScreen : MonoBehaviour
{
    public class Row
    {
        public string Code;
        public string Title;
        public string Detail;      // the length column: "3 sessions" over "~15 minutes", the progress, or "Completed"
        public string Payment = "-";   // the payment column: "$a fixed" and/or "$b per 100 points", "-" when the experiment states none
        public string Action;      // the button's caption
        public bool Enabled;
        public string Requires;    // the titles of the experiments to finish first, "-" for none
        public bool Unmet;         // locked: a prerequisite is not finished
        public int PillStyle;      // 0 accent, 1 good (completed), 2 muted (locked or closed): the colour of the length column
        public float Progress = -1f;   // the share of its parts done, for a bar under the length; negative: no bar
    }

    private const int MaxRows = 6;

    public const string ConsentCode = "@consent";
    public const string ContinueCode = "@continue";      // the strip's Continue (the completion code was entered on Prolific)
    public const string CashOutCode = "@cashout";        // the Cash out button or step 5

    public string ChosenCode { get; private set; }
    public bool Done => ChosenCode != null;

    public static MenuScreen Show(IList<Row> rows, string header, string footer, bool consentLink = false, MenuFlow flow = null)
    {
        Canvas canvas = UiStyle.Canvas("MenuScreen", null, 6000);
        canvas.gameObject.AddComponent<GraphicRaycaster>();
        if (FindAnyObjectByType<EventSystem>() == null)
        {
            new GameObject("EventSystem", typeof(EventSystem), typeof(InputSystemUIInputModule));
        }

        var screen = canvas.gameObject.AddComponent<MenuScreen>();
        screen.Build(rows, header, footer, consentLink, flow);
        return screen;
    }

    // The sessions among the first `parts` entries of a list of sessions.
    private static int CountSessions(IList<SessionConfig> list, int parts = int.MaxValue)
    {
        return Mathf.Min(list.Count, parts);
    }

    // The minutes of what a participant plays now: the experiment's estimate, or, for a reduced run, worked out from what is played.
    private static float MinutesOf(ExperimentConfig config, IList<SessionConfig> played)
    {
        return RunModes.Active ? ExperimentConfig.MinutesOf(played, RunModes.Short) : config.EstimatedMinutes;
    }

    // "~3 min left" from the seconds a run still needs (to the nearest minute), "under a minute left" at the end.
    private static string TimeLeftText(float seconds)
    {
        return seconds < 45f ? "under a minute left" : $"~{Mathf.Max(1f, Mathf.Round(seconds / 60f)):F0} min left";
    }

    // "3 sessions" over "~15 minutes" (two lines), or without the time when the experiment is not in this build.
    private static string LengthText(ExperimentConfig config, int sessions)
    {
        string count = sessions == 1 ? "1 session" : $"{sessions} sessions";
        return config != null ? $"{count}\n~{MinutesOf(config, RunModes.Apply(config.SessionsFor(StudyGroup.Current()))):F0} minutes" : count;
    }

    // The payment column, from the experiment's payment fields: "$a fixed" (what completing it pays), "$b per 100 points" (the bonus), both on two lines when it has both; "-" when it states neither.
    private static string PaymentText(ExperimentConfig config)
    {
        if (config == null || (config.PaymentFinish <= 0f && config.PaymentBonus <= 0f))
        {
            return "-";
        }

        string fixedPay = config.PaymentFinish > 0f ? $"${config.PaymentFinish:F2} fixed" : "";
        string bonus = config.PaymentBonus > 0f ? $"${config.PaymentBonus:F2} per {config.PaymentBonusPoints:F0} points" : "";
        return fixedPay.Length > 0 && bonus.Length > 0 ? $"{fixedPay} +\n{bonus}" : fixedPay + bonus;
    }

    // The rows for a logged-in participant: the server's experiments in its order, each with the standing it reported.
    public static List<Row> OnlineRows(IReadOnlyList<ExperimentStanding> standings, ExperimentCatalog catalog, MenuFlow flow = null)
    {
        var rows = new List<Row>();
        foreach (ExperimentStanding s in standings)
        {
            ExperimentConfig config = catalog != null ? catalog.Find(s.code) : null;
            List<SessionConfig> played = config != null ? RunModes.Apply(config.SessionsFor(StudyGroup.Current())) : null;
            int sessions = played != null ? CountSessions(played) : s.n_sessions;
            var row = new Row { Code = s.code, Title = s.title, Requires = RequiresText(config, catalog), Payment = PaymentText(config), Unmet = !s.unlocked };
            switch (s.status)
            {
                case "finished":
                    row.Action = config != null && !config.CountsTowardTotal && !MenuFlow.CarriesCode(s.code, standings, catalog) ? "Done" : "View";             // a practice experiment has nothing to view, except the one that carries the completion code
                    row.Enabled = row.Action == "View";
                    row.Detail = "Completed";
                    row.Progress = 1f;
                    row.PillStyle = 1;
                    break;
                case "in_progress":
                    // the server counts completed sessions (sessions_done)
                    row.Action = "Continue";
                    row.Enabled = s.unlocked;
                    if (played != null)
                    {
                        float shortFactor = RunModes.Active ? RunModes.Short : 1f;
                        row.Progress = ExperimentConfig.Progress(played, s.sessions_done, s.session_foraging_seconds, shortFactor);       // against the experiment's foraging time
                        row.Detail = $"{CountSessions(played, s.sessions_done)} of {sessions} · {TimeLeftText(ExperimentConfig.SecondsLeft(played, s.sessions_done, s.session_foraging_seconds, shortFactor))}";
                    }
                    else
                    {
                        row.Progress = s.n_sessions > 0 ? Mathf.Clamp01((s.sessions_done + s.session_progress) / s.n_sessions) : 0f;
                        row.Detail = "In progress";
                    }

                    break;
                case "none":
                    row.Detail = LengthText(config, sessions);
                    row.PillStyle = s.unlocked ? 0 : 2;
                    row.Action = "Start";
                    row.Enabled = s.unlocked;
                    break;
                default:
                    row.Detail = "Closed";
                    row.Action = "Closed";
                    row.PillStyle = 2;
                    break;
            }

            if (config == null && row.Enabled && s.status != "finished")
            {
                row.Detail = "Not available in this version of the game";
                row.Enabled = false;
            }

            // between entering the code on Prolific and pressing Continue, and after the cash-out, no study can be started or continued
            bool closed = flow != null && (flow.Current == MenuFlow.State.SubmitCode || flow.Current == MenuFlow.State.CashedOut);
            if (closed && (row.Action == "Start" || row.Action == "Continue"))
            {
                row.Enabled = false;
                row.PillStyle = 2;
            }

            rows.Add(row);
        }

        return rows;
    }

    // Without a server: every experiment of the catalog, unlocked.
    public static List<Row> OfflineRows(ExperimentCatalog catalog)
    {
        var rows = new List<Row>();
        if (catalog != null)
        {
            foreach (ExperimentConfig experiment in catalog.Experiments)
            {
                if (experiment != null)
                {
                    rows.Add(new Row
                    {
                        Code = experiment.Code, Title = experiment.Title, Detail = LengthText(experiment, CountSessions(RunModes.Apply(experiment.SessionsFor(StudyGroup.Current())))), Action = "Start", Enabled = true,
                        Requires = RequiresText(experiment, catalog), Payment = PaymentText(experiment)
                    });
                }
            }
        }

        return rows;
    }

    // The titles of the experiments to finish first, "-" for none.
    private static string RequiresText(ExperimentConfig config, ExperimentCatalog catalog)
    {
        if (config == null || config.Requires.Count == 0)
        {
            return "-";
        }

        var titles = new List<string>();
        foreach (string code in config.Requires)
        {
            ExperimentConfig required = catalog != null ? catalog.Find(code) : null;
            titles.Add(required != null ? required.Title : code);
        }

        return string.Join(", ", titles);
    }

    private const string MenuTitle = "Foraging Study";

    // The panel's columns (x from the row's centre): the name at the left edge, then the length, the prerequisite, the payment and the actions (the button).
    private const float PanelWidth = 1560f, RowWidth = 1448f, NameX = -542f, NameWidth = 300f, LengthX = -237f, LengthWidth = 250f, RequiresX = 13f, RequiresWidth = 190f, PaymentX = 298f, PaymentWidth = 320f, ButtonX = 583f, ButtonWidth = 190f;

    private void Build(IList<Row> rows, string header, string footer, bool consentLink, MenuFlow flow)
    {
        UiStyle.Backdrop(transform);
        int n = Mathf.Min(rows.Count, MaxRows);
        // with the pipeline strip above it the table is a little more compact
        float rowHeight = flow != null ? 84f : 96f, rowGap = flow != null ? 12f : 16f, headerHeight = flow != null ? 40f : 44f, pad = flow != null ? 36f : 48f;
        float height = pad * 2f + headerHeight + n * (rowHeight + rowGap) - rowGap;
        float tableY = 0f, titleY = height / 2f + 84f;
        if (flow != null)
        {
            // the title, the strip, the table and the bottom row (consent form, Cash out) share the screen's height with equal gaps between them
            float stripHeight = StripHeight(flow), screenTop = UiStyle.ReferenceResolution.y / 2f, titleHeight = 100f, topMargin = 44f;
            float titleBottom = screenTop - topMargin - titleHeight;
            float buttonsTop = -UiStyle.ReferenceResolution.y / 2f + 130f + 32f + (string.IsNullOrEmpty(footer) ? 0f : 60f);
            float gap = Mathf.Clamp((titleBottom - buttonsTop - stripHeight - height) / 3f, 20f, 72f);
            float stripTop = titleBottom - gap;
            BuildStrip(flow, stripTop - stripHeight / 2f, stripHeight);
            tableY = stripTop - stripHeight - gap - height / 2f;
            titleY = screenTop - topMargin - titleHeight / 2f;
        }

        Transform panel = UiStyle.Rounded(transform, "Panel", UiStyle.Glass, 0f, tableY, PanelWidth, height, UiStyle.PanelRadius).transform;
        float top = height / 2f - pad;
        Header(panel, "Experiment", NameX, NameWidth, top - headerHeight / 2f);
        Header(panel, "Length", LengthX, LengthWidth, top - headerHeight / 2f);
        Header(panel, "Prerequisite", RequiresX, RequiresWidth, top - headerHeight / 2f);
        Header(panel, "Payment", PaymentX, PaymentWidth, top - headerHeight / 2f);
        Header(panel, "Actions", ButtonX, ButtonWidth, top - headerHeight / 2f);
        float y = top - headerHeight - rowHeight / 2f;
        for (int i = 0; i < n; i++)
        {
            BuildRow(panel, rows[i], y, rowHeight);
            y -= rowHeight + rowGap;
        }

        UiStyle.Text(transform, "Title", MenuTitle, UiStyle.Title, TextAlignmentOptions.Center, 0f, titleY, 1288f, 100f).font = UiStyle.DisplayFont;

        // near the bottom of the screen: the consent form, which the participant may open again, and the Cash out button
        float buttonsY = -UiStyle.ReferenceResolution.y / 2f + 130f;
        float side = PanelWidth / 2f - 130f;
        if (consentLink)
        {
            UiStyle.Pill(transform, "Consent", "Consent form", flow != null ? -side : 0f, buttonsY, 260f, () => Choose(ConsentCode), true, 64f);
        }

        if (flow != null)
        {
            Button cash = UiStyle.Pill(transform, "CashOut", flow.CashOutCaption, side, buttonsY, 260f, () => Choose(CashOutCode), !flow.CashOutEnabled, 64f);
            cash.interactable = flow.CashOutEnabled;
            if (!string.IsNullOrEmpty(flow.CashOutHint))
            {
                UiStyle.Text(transform, "CashOutHint", flow.CashOutHint, UiStyle.Small, TextAlignmentOptions.MidlineRight, side - 150f - 380f, buttonsY, 760f, 40f, UiStyle.Muted);
            }
        }

        if (!string.IsNullOrEmpty(footer))
        {
            UiStyle.Text(transform, "Footer", footer, UiStyle.Small, TextAlignmentOptions.Center, 0f, buttonsY + 60f, 1288f, 36f, UiStyle.Muted);
        }
    }

    // The strip: nothing under the steps in the first two states, a note in the others, and in the submit state the code with Copy and Continue.
    private static float StripHeight(MenuFlow flow)
    {
        return flow.Note == null ? 96f : flow.Code != null ? 224f : 148f;
    }

    private void BuildStrip(MenuFlow flow, float centerY, float height)
    {
        Transform strip = UiStyle.Rounded(transform, "Strip", UiStyle.Glass, 0f, centerY, PanelWidth, height, UiStyle.PanelRadius).transform;
        const float stepWidth = 360f, stepGap = 12f, stepHeight = 56f;
        float stepY = height / 2f - 20f - stepHeight / 2f;
        for (int i = 0; i < flow.Steps.Length; i++)
        {
            float x = (i - (flow.Steps.Length - 1) / 2f) * (stepWidth + stepGap);
            int style = flow.Styles[i];
            Color fill = style == MenuFlow.Now ? UiStyle.Accent : style == MenuFlow.Done ? new Color(UiStyle.Good.r, UiStyle.Good.g, UiStyle.Good.b, 0.22f) : UiStyle.FieldGlass;
            Color ink = style == MenuFlow.Now ? UiStyle.Panel : style == MenuFlow.Done ? UiStyle.Good : UiStyle.Muted;
            Image box = UiStyle.Rounded(strip, "Step" + (i + 1), fill, x, stepY, stepWidth, stepHeight, 14f);
            TextMeshProUGUI label = UiStyle.Text(box.transform, "Label", flow.Steps[i], 24f, TextAlignmentOptions.Center, 0f, 0f, stepWidth - 16f, stepHeight, ink);
            label.font = UiStyle.BoldFont;
            label.enableAutoSizing = true;
            label.fontSizeMin = 16f;
            label.fontSizeMax = 24f;
            label.textWrappingMode = TextWrappingModes.NoWrap;
            if (i == flow.Steps.Length - 1 && flow.CashOutStep)
            {
                // the last step is a way to the Cash out page for a participant who does not find the button
                var button = box.gameObject.AddComponent<Button>();
                button.targetGraphic = box;
                button.onClick.AddListener(() => Choose(CashOutCode));
            }
        }

        if (flow.Note == null)
        {
            return;
        }

        UiStyle.Text(strip, "Note", flow.Note, 26f, TextAlignmentOptions.MidlineLeft, 0f, stepY - stepHeight / 2f - 36f, PanelWidth - 80f, 44f, UiStyle.Ink);
        if (flow.Code != null)
        {
            float rowY = -height / 2f + 20f + 32f;
            string code = flow.Code;
            Image codeBox = UiStyle.Rounded(strip, "CodeBox", UiStyle.FieldGlass, -PanelWidth / 2f + 40f + 200f, rowY, 400f, 64f, 16f);
            TextMeshProUGUI codeText = UiStyle.Text(codeBox.transform, "Code", code, 38f, TextAlignmentOptions.Center, 0f, 0f, 380f, 60f, UiStyle.Ink);
            codeText.characterSpacing = 3f;
            codeText.enableAutoSizing = true;
            codeText.fontSizeMin = 20f;
            codeText.fontSizeMax = 38f;
            codeText.textWrappingMode = TextWrappingModes.NoWrap;
            Button copy = UiStyle.Pill(strip, "Copy", "Copy", -PanelWidth / 2f + 40f + 400f + 20f + 80f, rowY, 160f, null, true, 64f);
            TextMeshProUGUI copyLabel = copy.GetComponentInChildren<TextMeshProUGUI>();
            copy.onClick.AddListener(() =>
            {
                Clipboard.Copy(code);
                copyLabel.text = "Copied";
            });
            UiStyle.Pill(strip, "Continue", "Continue", -PanelWidth / 2f + 40f + 400f + 20f + 160f + 20f + 100f, rowY, 200f, () => Choose(ContinueCode), false, 64f);
        }
    }

    private void Choose(string code)
    {
        ChosenCode = code;
        Destroy(gameObject);
    }

    private static void Header(Transform panel, string caption, float x, float width, float y)
    {
        UiStyle.Text(panel, "Header_" + caption, caption, 22f, TextAlignmentOptions.MidlineLeft, x, y, width, 34f, UiStyle.Muted).font = UiStyle.BoldFont;
    }

    private void BuildRow(Transform panel, Row row, float y, float height)
    {
        Transform r = UiStyle.Rounded(panel, "Row_" + row.Code, UiStyle.FieldGlass, 0f, y, RowWidth, height, 22f).transform;
        bool dim = !row.Enabled && row.Action != "View" && row.Action != "Done";
        TextMeshProUGUI name = UiStyle.Text(r, "Name", row.Title, 38f, TextAlignmentOptions.MidlineLeft, NameX, 0f, NameWidth, 56f, dim ? UiStyle.Muted : UiStyle.Ink);
        name.font = UiStyle.DisplayFont;
        name.enableAutoSizing = true;                                  // a long title shrinks to its column
        name.fontSizeMin = 24f;
        name.fontSizeMax = 38f;
        name.textWrappingMode = TextWrappingModes.NoWrap;

        Color tint = row.PillStyle == 1 ? UiStyle.Good : row.PillStyle == 2 ? UiStyle.Muted : new Color(0.66f, 0.80f, 1f);
        bool bar = row.Progress >= 0f;
        bool twoLines = row.Detail != null && row.Detail.Contains("\n");
        TextMeshProUGUI length = UiStyle.Text(r, "Length", row.Detail, twoLines ? 24f : 26f, TextAlignmentOptions.MidlineLeft, LengthX, bar ? 12f : 0f, LengthWidth, twoLines ? 68f : 40f, tint);
        length.font = UiStyle.BoldFont;
        length.textWrappingMode = TextWrappingModes.NoWrap;
        if (bar)
        {
            // a finished experiment is a full green bar, one under way a partly filled accent one
            const float barWidth = 240f;
            float left = LengthX - LengthWidth / 2f;
            UiStyle.Rounded(r, "Bar", new Color(1f, 1f, 1f, 0.12f), left + barWidth / 2f, -22f, barWidth, 10f, 5f);
            float fillWidth = Mathf.Max(barWidth * row.Progress, 10f);
            UiStyle.Rounded(r, "BarFill", row.PillStyle == 1 ? UiStyle.Good : UiStyle.Accent, left + fillWidth / 2f, -22f, fillWidth, 10f, 5f);
        }

        TextMeshProUGUI requires = UiStyle.Text(r, "Requires", row.Requires, 26f, TextAlignmentOptions.MidlineLeft, RequiresX, 0f, RequiresWidth, 56f,
            row.Unmet ? new Color(0.95f, 0.62f, 0.45f) : row.Requires == "-" ? UiStyle.Muted : UiStyle.Ink);
        requires.font = UiStyle.DisplayFont;
        requires.enableAutoSizing = true;
        requires.fontSizeMin = 18f;
        requires.fontSizeMax = 26f;
        requires.textWrappingMode = TextWrappingModes.NoWrap;

        TextMeshProUGUI payment = UiStyle.Text(r, "Payment", row.Payment, 22f, TextAlignmentOptions.MidlineLeft, PaymentX, 0f, PaymentWidth, 68f, row.Payment == "-" ? UiStyle.Muted : dim ? UiStyle.Muted : UiStyle.Ink);
        payment.font = UiStyle.DisplayFont;
        payment.textWrappingMode = TextWrappingModes.NoWrap;

        string code = row.Code;
        Button button = UiStyle.Pill(r, "Button", row.Action, ButtonX, 0f, ButtonWidth, () => Choose(code), row.Action == "View" || row.Action == "Done", 64f);
        button.interactable = row.Enabled;
    }
}
