using System.Collections.Generic;

// The Prolific pipeline as the menu shows it (docs/DECISIONS.md, "Prolific: one shared code, the bonus at cash out"; "Payment: the tutorial pays the fixed amount", 2026-12-04): four steps in a strip
// above the table (1 the tutorial, which carries the completion code and its fixed payment, 2 submit the code on Prolific and press Continue, 3 the studies, paid by a bonus on their points, 4 cash out),
// the one note each state carries, and the Cash out button's state. It is worked out from the standings the server reported and the participant's three stamps (ParticipantSession); the
// server enforces the rules (confirm-code, cash-out, run-start), this only shows them. Null for a menu with nothing to show (no study after the tutorial in the build).
public class MenuFlow
{
    public enum State { Tutorial, SubmitCode, Optional, CashedOut }

    public const int Pending = 0, Done = 1, Now = 2;          // a step's style

    public State Current;
    public string[] Steps;
    public int[] Styles;
    public bool CashOutStep;          // the last step is a button (the studies are open)
    public string Note;               // under the steps; null for none
    public string Code;               // shown with Copy and Continue (state SubmitCode)
    public string CashOutCaption;
    public bool CashOutEnabled;
    public string CashOutHint;        // beside the disabled Cash out button

    public static MenuFlow For(IReadOnlyList<ExperimentStanding> standings, ExperimentCatalog catalog)
    {
        ExperimentStanding tutorial = null;
        var studies = new List<string>();
        float bonus = 0f, bonusPoints = 100f;
        foreach (ExperimentStanding s in standings)
        {
            if (tutorial == null)
            {
                tutorial = s;
                continue;
            }

            studies.Add(s.title);
            ExperimentConfig config = catalog != null ? catalog.Find(s.code) : null;
            if (config != null && bonus <= 0f && config.PaymentBonus > 0f)
            {
                bonus = config.PaymentBonus;
                bonusPoints = config.PaymentBonusPoints;
            }
        }

        if (tutorial == null || studies.Count == 0)
        {
            return null;
        }

        State state = ParticipantSession.CashedOut ? State.CashedOut
            : ParticipantSession.CodeConfirmed ? State.Optional
            : ParticipantSession.CompletionCode != null ? State.SubmitCode
            : State.Tutorial;
        var flow = new MenuFlow { Current = state };
        string shorts = Group(studies, ", ");
        flow.Steps = new[]
        {
            "1  " + tutorial.title,
            state == State.SubmitCode ? "2  Submit code now" : state >= State.Optional ? "2  Submitted" : "2  Submit code",
            state == State.CashedOut ? "3  Studies" : "3  " + shorts,
            state == State.CashedOut ? "4  Cashed out" : "4  Cash out"
        };
        flow.Styles = state switch
        {
            State.Tutorial => new[] { Now, Pending, Pending, Pending },
            State.SubmitCode => new[] { Done, Now, Pending, Pending },
            State.Optional => new[] { Done, Done, Now, Now },
            _ => new[] { Done, Done, Done, Done }
        };
        flow.CashOutStep = state == State.Optional;
        flow.CashOutEnabled = state == State.Optional;
        flow.CashOutCaption = state == State.CashedOut ? "Cashed out" : "Cash out";
        switch (state)
        {
            case State.SubmitCode:
                flow.Note = "Enter this completion code on Prolific now, so your submission does not time out. Then press the continue button.";
                flow.Code = ParticipantSession.CompletionCode;
                flow.CashOutHint = "Press Continue above first.";
                break;
            case State.Optional:
                string rate = bonus > 0f ? $" It pays a bonus of ${bonus:F2} per {bonusPoints:F0} points." : "";
                flow.Note = $"Completing {Group(studies, " and ")} is optional and earns bonus pay.{rate} When you are done, press Cash out for your bonus.";
                break;
            case State.CashedOut:
                flow.Note = "Your scores have been recorded. Please allow a few days for bonus payments.";
                break;
            default:
                break;
        }

        return flow;
    }

    // Whether a finished experiment's screen shows the completion code: the first experiment of the list (the tutorial) carries the one shared code, and its screen shows it every time it is opened, as when
    // it finished. Without the server's standings (no data server) the code is shown until the participant has confirmed it.
    public static bool CarriesCode(string code, IReadOnlyList<ExperimentStanding> standings, ExperimentCatalog catalog)
    {
        if (standings == null || standings.Count == 0)
        {
            return !ParticipantSession.CodeConfirmed;
        }

        return standings[0].code == code;
    }

    // "Study B" and "Study C" -> "Studies B, C" (or "Studies B and C" with `joiner` " and "); one -> "Study B"; titles that are not "Study X" are joined as they are.
    private static string Group(List<string> titles, string joiner)
    {
        if (titles.Count == 0)
        {
            return "other studies";
        }

        const string prefix = "Study ";
        List<string> names = titles.TrueForAll(t => t.StartsWith(prefix)) ? titles.ConvertAll(t => t.Substring(prefix.Length)) : titles;
        string joined = names.Count == 1 ? names[0] : string.Join(", ", names.GetRange(0, names.Count - 1)) + joiner + names[names.Count - 1];
        return titles.TrueForAll(t => t.StartsWith(prefix)) ? (titles.Count == 1 ? "Study " : "Studies ") + joined : joined;
    }
}
