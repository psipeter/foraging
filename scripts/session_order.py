"""The play order of an experiment whose sessions are shuffled for every participant (PI, 2026-12-08; the C# twin is `Assets/Scripts/Session/SessionOrder.cs`: change both).

PCX: every participant plays the three base sessions (`PCX_S1`..`S3`) and their three transposed copies (`PCX_M1`..`M3`) in a random order, so that nothing tells which session is easier. The order is a function of the participant,
so a participant who returns (resume) gets the same order and a reader of the data can recompute it: the seed text is `<participant id>|<experiment code>` (the participant id the server returned; `local` offline), hashed with
FNV-1a (64 bit) and fed to a SplitMix64 stream; a Fisher-Yates shuffle with that stream is redrawn until no two sessions of the same *complexity* are next to each other (a session's key is its name after the underscore without
its first letter: `PCX_S2` and `PCX_M2` are both `2`: the copy of a session just played would be recognised, which is what the shuffle is for to avoid). When 10000 draws fail (impossible for the six of PCX) the last draw stands.

    ./venv/bin/python scripts/session_order.py <participant id> [code] [session names...]
"""

import sys

MASK = (1 << 64) - 1
ATTEMPTS = 10000


def fnv1a(text):
    h = 0xCBF29CE484222325
    for b in text.encode("utf-8"):
        h = ((h ^ b) * 0x100000001B3) & MASK
    return h


class SplitMix64:
    def __init__(self, seed):
        self.state = seed & MASK

    def next(self):
        self.state = (self.state + 0x9E3779B97F4A7C15) & MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
        return z ^ (z >> 31)


def key_of(name):
    """The complexity of a session name: what follows the underscore after its first letter (`PCX_S2` -> `2`)."""
    tail = name.split("_", 1)[-1]
    return tail[1:]


def permutation(keys, seed_text):
    """The shuffled indices of `keys`: the first draw of a seeded Fisher-Yates shuffle in which no two neighbours have the same key."""
    rng = SplitMix64(fnv1a(seed_text))
    n = len(keys)
    order = list(range(n))
    for _ in range(ATTEMPTS):
        order = list(range(n))
        for i in range(n - 1, 0, -1):
            j = rng.next() % (i + 1)
            order[i], order[j] = order[j], order[i]
        if all(keys[order[i]] != keys[order[i + 1]] for i in range(n - 1)):
            return order
    return order


def play_order(names, participant_id, code):
    """`names` (the experiment's sessions in their listed order) in the participant's order."""
    seed = f"{participant_id or 'local'}|{code}"
    return [names[i] for i in permutation([key_of(n) for n in names], seed)]


if __name__ == "__main__":
    pid = sys.argv[1]
    code = sys.argv[2] if len(sys.argv) > 2 else "PCX"
    names = sys.argv[3:] or [f"{code}_{k}{n}" for k in "SM" for n in (1, 2, 3)]
    print(" ".join(play_order(names, pid, code)))
