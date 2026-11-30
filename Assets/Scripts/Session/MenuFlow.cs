using System.Collections.Generic;

// The Prolific pipeline as the menu shows it (docs/DECISIONS.md, "Prolific: one shared code, the bonus at cash out"): five steps in a strip above the table
// (1 the tutorial, 2 the first study, 3 submit the code on Prolific and press Continue, 4 the optional studies, 5 cash out), the one note each state carries,
// and the Cash out button's state. It is worked out from the standings the server reported and the participant's three stamps (ParticipantSession); the
// server enforces the rules (confirm-code, cash-out, run-start), this only shows them. Null for a menu with nothing to show (no counted study in the build).
public class MenuFlow
{
    public enum State { Tutorial, FirstStudy, SubmitCode, Optional, CashedOut }

    public const int Pending = 0, Done = 1, Now = 2;          // a step's style

    public State Current;
    public string[] Steps;
    public int[] Styles;
    public bool CashOutStep;          // step 5 is a button (the optional play is on)
    public string Note;               // under the steps; null for none
    public string Code;               // shown with Copy and Continue (state SubmitCode)
    public string CashOutCaption;
    public bool CashOutEnabled;
    public string CashOutHint;        // beside the disabled Cash out button

    public static MenuFlow For(IReadOnlyList<ExperimentStanding> standings, ExperimentCatalog catalog)
    {
        ExperimentStanding first = null;
        var optional = new List<string>();
        bool tutorialDone = true;
        foreach (ExperimentStanding s in standings)
        {
            ExperimentConfig config = catalog != null ? catalog.Find(s.code) : null;
            if (config != null && !config.CountsTowardTotal)
            {
                tutorialDone &= s.status == "finished";
            }
            else if (first == null)
            {
                first = s;
            }
            else
            {
                optional.Add(s.title);
            }
        }

        if (first == null)
        {
            return null;
        }

        State state = ParticipantSession.CashedOut ? State.CashedOut
            : ParticipantSession.CodeConfirmed ? State.Optional
            : ParticipantSession.CompletionCode != null ? State.SubmitCode
            : tutorialDone ? State.FirstStudy : State.Tutorial;
        var flow = new MenuFlow { Current = state };
        string shorts = string.Join(", ", optional.ConvertAll(Short));
        flow.Steps = new[]
        {
            "1  Tutorial",
            "2  " + first.title,
            state == State.SubmitCode ? "3  Submit code now" : state >= State.Optional ? "3  Submitted" : "3  Submit code",
            state == State.CashedOut ? "4  Optional play" : "4  Optional: " + shorts,
            state == State.CashedOut ? "5  Cashed out" : "5  Cash out"
        };
        flow.Styles = state switch
        {
            State.Tutorial => new[] { Now, Pending, Pending, Pending, Pending },
            State.FirstStudy => new[] { Done, Now, Pending, Pending, Pending },
            State.SubmitCode => new[] { Done, Done, Now, Pending, Pending },
            State.Optional => new[] { Done, Done, Done, Now, Now },
            _ => new[] { Done, Done, Done, Done, Done }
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
                flow.Note = $"Completing the {Names(optional)} is optional and earns bonus pay. When you are done, press Cash out for your bonus.";
                break;
            case State.CashedOut:
                flow.Note = "Your scores have been recorded. Please allow a few days for bonus payments.";
                break;
            default:
                flow.CashOutHint = $"Finish the {first.title} first.";
                break;
        }

        return flow;
    }

    // What a finished study's screen says under the points (null: nothing): the code to enter on Prolific, or where the bonus comes from.
    public static string FinishNote(bool codeShown, bool counts)
    {
        if (!counts || ParticipantSession.CashedOut)
        {
            return null;
        }

        return codeShown ? "Enter this code on Prolific now, then go back to the menu and press Continue."
            : ParticipantSession.LoggedIn ? "Points are paid as bonus when you cash out from the menu." : null;
    }

    // "Spacing study" -> "Spacing".
    private static string Short(string title)
    {
        const string suffix = " study";
        return title.EndsWith(suffix) ? title.Substring(0, title.Length - suffix.Length) : title;
    }

    // "Spacing and Sparsity studies" (or "Spacing study"); titles that do not all end in "study" are joined as they are.
    private static string Names(List<string> titles)
    {
        if (titles.Count == 0)
        {
            return "other studies";
        }

        bool allStudies = titles.TrueForAll(t => t.EndsWith(" study"));
        List<string> names = allStudies ? titles.ConvertAll(Short) : titles;
        string joined = names.Count == 1 ? names[0] : string.Join(", ", names.GetRange(0, names.Count - 1)) + " and " + names[names.Count - 1];
        return allStudies ? joined + (titles.Count == 1 ? " study" : " studies") : joined;
    }
}
