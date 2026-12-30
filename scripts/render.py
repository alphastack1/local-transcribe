import json
import re


def time(s, ms=False):
    sec, frac = divmod(round(1000 * s), 1000)
    h, r = divmod(sec, 3600)
    m, sec = divmod(r, 60)
    return f"{h:02d}:{m:02d}:{sec:02d}" + (f",{frac:03d}" if ms else "")


def render(file, out, words, voices, names, spellings=None):
    from collections import defaultdict

    labels = names.get(file.stem, {})
    turns = []
    i = 0
    for a, b, w, conf in words:
        mid = (a + b) / 2
        while i < len(voices) and voices[i][1] < a - 1.5:
            i += 1
        scores = defaultdict(float)
        for start, end, sp in voices[i : i + 40]:
            if start > b + 1.5:
                break
            overlap = max(0, min(end, b) - max(start, a))
            score = overlap + 0.04 * (start <= mid <= end)
            if score > 0:
                scores[str(sp)] += score
        if not scores and voices:
            neighbor = min(
                voices[max(0, i - 1) : i + 10],
                key=lambda v: max(v[0] - mid, mid - v[1], 0),
            )
            if max(neighbor[0] - mid, mid - neighbor[1]) < 0.8:
                scores[str(neighbor[2])] = 0.001
        ranked = sorted(scores, key=scores.get, reverse=True)
        sp = ranked[0] if ranked else "?"
        uncertain = len(ranked) > 1 and scores[ranked[1]] >= 0.65 * scores[sp]
        if uncertain and turns and turns[-1]["id"] in ranked[:2]:
            sp = turns[-1]["id"]
        if sp == "?" and turns and a - turns[-1]["end"] < 0.35:
            sp = turns[-1]["id"]
        if (
            not turns
            or sp != turns[-1]["id"]
            or a - turns[-1]["end"] > 2
            or (
                a - turns[-1]["start"] > 25
                and (
                    turns[-1]["text"].endswith((".", "?", "!"))
                    or a - turns[-1]["start"] > 44
                )
            )
        ):
            turns.append(
                dict(
                    start=a,
                    end=b,
                    id=sp,
                    speaker=labels.get(sp, "Speaker " + sp if sp != "?" else "Unclear"),
                    text="",
                    overlap=False,
                )
            )
        turn = turns[-1]
        turn["text"] += w
        turn["end"] = b
        turn["overlap"] |= uncertain
    for turn in turns:
        text = turn["text"].strip()
        for old, new in (spellings or {}).items():
            text = re.sub(
                r"(?<!\w)" + re.escape(old) + r"(?!\w)", lambda _: new, text, flags=re.I
            )
        turn["text"] = text
    (out / (file.stem + ".json")).write_text(
        json.dumps(turns, ensure_ascii=False, indent=1), encoding="utf8"
    )
    with (out / (file.stem + ".txt")).open("w", encoding="utf-8-sig") as f:
        print(
            file.name,
            "• Local transcript",
            "\nAutomatic transcription and speaker labels. Check names, figures and overlapping speech against the audio.\n",
            file=f,
        )
        for t in turns:
            print(f"[{time(t['start'])}] {t['speaker']}  {t['text']}\n", file=f)
    return turns
