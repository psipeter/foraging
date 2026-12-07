using System.Collections.Generic;
using UnityEngine;

// Short feedback sounds, synthesized at startup (no audio assets). Add a cue by adding a value to Cue, a
// synthesizer for it in BuildClips, and a call to Play from whatever event should trigger it.
public class FeedbackAudio : MonoBehaviour
{
    private enum Cue
    {
        FruitPick,
        BushExhausted,
        SelectionPick,
        StagePick,
        StageUnpick,
        SelectionDone,
        PopupOpen,
        StarTail,
        StarFifth,
        StarThump
    }

    public SessionConfig sessionConfig;

    private const int SampleRate = 44100;
    private const int VoiceCount = 12;          // the end screen's star tails ring over one another
    private const float PickToneHz = 440f;
    private static readonly float[] StarSemitones = { 0f, 2f, 4f, 7f, 12f };          // the five stars climb a major pentatonic scale (A, B, C#, E, A) inside the bush tones' octave (PI, 2026-12-07)

    private readonly Dictionary<Cue, AudioClip> _clips = new Dictionary<Cue, AudioClip>();
    private AudioSource[] _voices;
    private int _nextVoice;

    private void Awake()
    {
        _voices = new AudioSource[VoiceCount];
        for (int i = 0; i < VoiceCount; i++)
        {
            AudioSource voice = gameObject.AddComponent<AudioSource>();
            voice.playOnAwake = false;
            voice.spatialBlend = 0f;
            _voices[i] = voice;
        }

        BuildClips();
    }

    private void OnEnable()
    {
        HarvestManager.OnFruitCollected += HandleFruitCollected;
        HarvestManager.OnBushExhausted += HandleBushExhausted;
        SelectionBreak.OnSetScored += HandleSetScored;
        SelectionStage.OnClicked += HandleStageClicked;
        InstructionsScreen.OnOpened += HandlePopupOpened;
        ScoreScreen.OnStarShown += HandleStarShown;
    }

    private void OnDisable()
    {
        HarvestManager.OnFruitCollected -= HandleFruitCollected;
        HarvestManager.OnBushExhausted -= HandleBushExhausted;
        SelectionBreak.OnSetScored -= HandleSetScored;
        SelectionStage.OnClicked -= HandleStageClicked;
        InstructionsScreen.OnOpened -= HandlePopupOpened;
        ScoreScreen.OnStarShown -= HandleStarShown;
    }

    // The selection set was scored: one chime, always the same (it says the set is done, not how it went).
    private void HandleSetScored()
    {
        Play(Cue.SelectionDone, 1f);
    }

    // A click in the selection minigame: a quiet soft low thup, a little lower for an unpick.
    private void HandleStageClicked(bool picked)
    {
        Play(picked ? Cue.StagePick : Cue.StageUnpick, 1f, 0.55f);
    }

    // A star of the end screen's rating fills (PI, 2026-12-07): the fruit blip at the star's note of a major pentatonic scale inside the bush tones' octave (440 to 880 Hz, scaled with pitchSemitoneRange),
    // with a soft tail that rings on, so the notes of the run stack into a chord; the fifth star adds a fifth above and a low thump.
    private void HandleStarShown(int star)
    {
        float range = sessionConfig != null ? sessionConfig.PitchSemitoneRange : 12f;
        float pitch = Mathf.Pow(2f, StarSemitones[star] * (range / 12f) / 12f);
        Play(Cue.FruitPick, pitch);
        Play(Cue.StarTail, pitch, 0.4f);
        if (star == StarSemitones.Length - 1)
        {
            Play(Cue.StarFifth, pitch, 0.25f);
            Play(Cue.StarThump, 1f, 0.9f);
        }
    }

    // An instruction popup opens: one quiet pip, the same for every popup.
    private void HandlePopupOpened()
    {
        Play(Cue.PopupOpen, 1f, 0.45f);
    }

    private void HandleFruitCollected(float amount, Vector3 worldPos)
    {
        // A selection never reveals the reward, so its pick sound is a different, neutral sound that never changes
        // pitch. (The main pick sound rises in pitch with the reward, and reusing it, even at a fixed pitch, would
        // pair the harvest with that low-versus-high-reward cue.)
        if (SelectionBreak.Active)
        {
            Play(Cue.SelectionPick, 1f);
            return;
        }

        float max = sessionConfig != null ? Mathf.Max(sessionConfig.RewardFeedbackMax, 0.0001f) : 6f;
        float semitones = sessionConfig != null ? sessionConfig.PitchSemitoneRange : 0f;
        float t = Mathf.Clamp01(amount / max);
        Play(Cue.FruitPick, Mathf.Pow(2f, semitones * t / 12f));
    }

    private void HandleBushExhausted()
    {
        Play(Cue.BushExhausted, 1f);
    }

    private void Play(Cue cue, float pitch, float gain = 1f)
    {
        if (!_clips.TryGetValue(cue, out AudioClip clip))
        {
            return;
        }

        AudioSource voice = _voices[_nextVoice];
        _nextVoice = (_nextVoice + 1) % VoiceCount;
        voice.pitch = pitch;
        voice.volume = (sessionConfig != null ? sessionConfig.SfxVolume : 0.5f) * gain;
        voice.clip = clip;
        voice.Play();
    }

    private void BuildClips()
    {
        // Pick: a short bright blip (fundamental + soft harmonics, fast exponential decay). The fundamental is the lowest tone, the one a fruit worth nothing gets, the same in every session;
        // the pitch rises from it by `pitchSemitoneRange` (an octave) as the fruit's points go from 0 to the session's `rewardFeedbackMax`.
        _clips[Cue.FruitPick] = Synthesize("FruitPick", 0.16f, (t) =>
            (Mathf.Sin(2f * Mathf.PI * PickToneHz * t)
             + 0.35f * Mathf.Sin(2f * Mathf.PI * 2f * PickToneHz * t)
             + 0.12f * Mathf.Sin(2f * Mathf.PI * 3f * PickToneHz * t)) * Mathf.Exp(-t * 24f));

        // Selection pick: a very short, soft, low "bloop" that falls in pitch (the main pick blip is bright and has a
        // fixed upward contour), so it cannot be mistaken for the reward cue. At a selection's fast per-fruit rate it
        // reads as a quick run of ticks.
        const float length = 0.045f;
        _clips[Cue.SelectionPick] = Synthesize("SelectionPick", length, (t) =>
        {
            const float f0 = 480f, f1 = 300f;
            float phase = 2f * Mathf.PI * (f0 * t + (f1 - f0) * t * t / (2f * length));
            return Mathf.Sin(phase) * Mathf.Exp(-t * 55f);
        });

        // The selection minigame's clicks, chosen by ear (PI, 2026-11-30): a soft low "thup", 30 ms, 320 Hz for a pick and 230 Hz for an unpick, quiet (the most minimal of the candidates); neutral, the same for every bush.
        _clips[Cue.StagePick] = Synthesize("StagePick", 0.03f, (t) => Mathf.Sin(2f * Mathf.PI * 320f * t) * Mathf.Exp(-t * 120f));
        _clips[Cue.StageUnpick] = Synthesize("StageUnpick", 0.03f, (t) => Mathf.Sin(2f * Mathf.PI * 230f * t) * Mathf.Exp(-t * 120f));

        // Selection done: a soft rising triad (C, E, G) of bell-like notes, slower and lower than the reward blip and the exhausted chime, so it is its own sound.
        _clips[Cue.SelectionDone] = Synthesize("SelectionDone", 0.9f, (t) =>
        {
            float sum = 0f;
            float[] notes = { 523.25f, 659.25f, 783.99f };
            for (int i = 0; i < notes.Length; i++)
            {
                float local = t - i * 0.12f;
                if (local > 0f)
                {
                    sum += (Mathf.Sin(2f * Mathf.PI * notes[i] * local) + 0.25f * Mathf.Sin(2f * Mathf.PI * notes[i] * 2f * local)) * Mathf.Exp(-local * 5f);
                }
            }

            return 0.55f * sum;
        });

        // Popup open: a single soft, low pip (a sine and a quiet fifth above, fast decay): short, quiet and unlike the reward cues.
        _clips[Cue.PopupOpen] = Synthesize("PopupOpen", 0.14f, (t) =>
            (Mathf.Sin(2f * Mathf.PI * 440f * t) + 0.2f * Mathf.Sin(2f * Mathf.PI * 660f * t)) * Mathf.Exp(-t * 30f));

        // The end screen's star tails: a sine with a quiet octave that rings on for about 2.4 s (PI, 2026-12-07; slightly shorter than first mocked), a fifth above with a longer ring for the fifth star, and a low soft thump.
        _clips[Cue.StarTail] = Synthesize("StarTail", 2.4f, (t) => (Mathf.Sin(2f * Mathf.PI * PickToneHz * t) + 0.3f * Mathf.Sin(2f * Mathf.PI * 2f * PickToneHz * t)) * Mathf.Exp(-t * 2.8f));
        _clips[Cue.StarFifth] = Synthesize("StarFifth", 2.4f, (t) => Mathf.Sin(2f * Mathf.PI * PickToneHz * 1.5f * t) * Mathf.Exp(-t * 2f));
        _clips[Cue.StarThump] = Synthesize("StarThump", 0.25f, (t) => Mathf.Sin(2f * Mathf.PI * 110f * t) * Mathf.Exp(-t * 16f));

        // Exhausted: two soft rising chime notes.
        _clips[Cue.BushExhausted] = Synthesize("BushExhausted", 0.55f, (t) =>
        {
            float a = Mathf.Sin(2f * Mathf.PI * 659.3f * t) * Mathf.Exp(-t * 9f);
            float t2 = t - 0.09f;
            float b = t2 > 0f ? Mathf.Sin(2f * Mathf.PI * 987.8f * t2) * Mathf.Exp(-t2 * 9f) : 0f;
            return a + 0.9f * b;
        });
    }

    // Renders wave(t) for `seconds`, with a 4 ms attack to avoid clicks, normalized to a safe peak.
    private static AudioClip Synthesize(string name, float seconds, System.Func<float, float> wave)
    {
        int count = Mathf.CeilToInt(seconds * SampleRate);
        var data = new float[count];
        float peak = 0.0001f;
        for (int i = 0; i < count; i++)
        {
            float t = i / (float)SampleRate;
            float attack = Mathf.Clamp01(t / 0.004f);
            data[i] = wave(t) * attack;
            peak = Mathf.Max(peak, Mathf.Abs(data[i]));
        }

        for (int i = 0; i < count; i++)
        {
            data[i] *= 0.7f / peak;
        }

        AudioClip clip = AudioClip.Create(name, count, 1, SampleRate, false);
        clip.SetData(data, 0);
        return clip;
    }
}
