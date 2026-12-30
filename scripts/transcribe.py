import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

os.environ.update(HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1", OMP_NUM_THREADS="2")
dlls = []
for d in (Path(sys.prefix) / "Lib/site-packages/nvidia").glob("*/bin"):
    os.environ["PATH"] = str(d) + os.pathsep + os.environ["PATH"]
    dlls.append(os.add_dll_directory(str(d)))
import subprocess

from faster_whisper.audio import decode_audio

p = argparse.ArgumentParser()
p.add_argument("files", type=Path, nargs="+")
p.add_argument("--out", required=True, type=Path)
p.add_argument("--speakers", type=int, default=-1)
p.add_argument("--language", default="en")
p.add_argument("--device", default="cpu")
p.add_argument("--phase", choices=["asr", "voices", "render", "all"], default="all")
p.add_argument("--terms", default="")
p.add_argument("--names", type=Path)
p.add_argument("--spellings", type=Path)
p.add_argument("--models", type=Path, required=True)
a = p.parse_args()
work = a.out / "work"
work.mkdir(parents=True, exist_ok=True)


def save(f, rows):
    t = f.with_suffix(".tmp")
    t.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf8")
    t.replace(f)


def load(f):
    return json.loads(f.read_text(encoding="utf-8-sig"))


def stamp(s):
    h, r = divmod(int(s), 3600)
    m, s = divmod(r, 60)
    return f"{h:02}:{m:02}:{s:02}"


def diarize(x):
    import sherpa_onnx as s

    cfg = s.OfflineSpeakerDiarizationConfig(
        segmentation=s.OfflineSpeakerSegmentationModelConfig(
            pyannote=s.OfflineSpeakerSegmentationPyannoteModelConfig(
                model=str(a.models / "segment.onnx")
            ),
            num_threads=2,
        ),
        embedding=s.SpeakerEmbeddingExtractorConfig(
            model=str(a.models / "speaker.onnx"), num_threads=2
        ),
        clustering=s.FastClusteringConfig(num_clusters=a.speakers, threshold=0.55),
        min_duration_on=0.24,
        min_duration_off=0.32,
    )
    model = s.OfflineSpeakerDiarization(cfg)

    def progress(i, n):
        if i % 100 == 0:
            print("Voice analysis", i, n, flush=True)
        return 0

    res = model.process(x, callback=progress)
    return [
        [round(seg.start, 3), round(seg.end, 3), seg.speaker]
        for seg in res.sort_by_start_time()
    ]


engine = None


def recognize(x, folder):
    global engine
    if engine is None:
        import ctranslate2 as ct
        from faster_whisper import BatchedInferencePipeline, WhisperModel

        device = (
            ("cuda" if ct.get_cuda_device_count() else "cpu")
            if a.device == "auto"
            else a.device
        )
        print("Using", device, flush=True)
        engine = BatchedInferencePipeline(
            model=WhisperModel(
                str(a.models / "medium"),
                device=device,
                compute_type="int8_float16" if device == "cuda" else "int8",
                cpu_threads=5,
                local_files_only=True,
            )
        )
    words = []
    for i, start in enumerate(range(0, len(x), 16000 * 360)):
        chunk = folder / f"part{i:03}.json"
        if not chunk.exists():
            off = start / 16000
            segs, _ = engine.transcribe(
                x[start : start + 16000 * 360],
                language=a.language if a.language != "auto" else None,
                beam_size=4,
                chunk_length=16,
                batch_size=2,
                word_timestamps=True,
                vad_filter=True,
                hotwords=a.terms or None,
            )
            rows = [
                [
                    round(off + w.start, 3),
                    round(off + w.end, 3),
                    w.word,
                    round(w.probability, 3),
                ]
                for seg in segs
                for w in seg.words or []
            ]
            save(chunk, rows)
        words.extend(load(chunk))
        print(
            "Transcribed through",
            stamp(min(len(x) / 16000, start / 16000 + 360)),
            len(words),
            "words",
            flush=True,
        )
    return words


def main():
    if len({f.stem.casefold() for f in a.files}) != len(a.files):
        p.error("Use a separate output directory per duplicate file stem")
    if a.speakers == 0 or a.speakers < -1:
        p.error("Specify a positive speaker count or omit --speakers")
    if a.phase == "all":
        args = [
            sys.executable,
            "-X",
            "utf8",
            "-u",
            __file__,
            "--out",
            str(a.out),
            "--speakers",
            str(a.speakers),
            "--models",
            str(a.models),
            "--language",
            a.language,
            "--device",
            a.device,
            "--terms",
            a.terms,
        ]
        for attr in ("names", "spellings"):
            if getattr(a, attr):
                args.extend(["--" + attr, str(getattr(a, attr))])
        task = lambda stage: args + ["--phase", stage, "--"] + list(map(str, a.files))
        voice_job = subprocess.Popen(task("voices"))
        try:
            subprocess.run(task("asr"), check=True)
            if voice_job.wait() != 0:
                raise RuntimeError("Voice analysis failed")
        finally:
            if voice_job.poll() is None:
                voice_job.terminate()
        subprocess.run(task("render"), check=True)
        return
    for file in a.files:
        sig = [
            str(file.resolve()),
            file.stat().st_size,
            file.stat().st_mtime_ns,
            a.terms,
            a.language,
            str(a.models),
        ]
        folder = work / (
            file.stem + "-" + hashlib.sha256(json.dumps(sig).encode()).hexdigest()[:10]
        )
        folder.mkdir(exist_ok=True)
        wf = folder / "words.json"
        vf = folder / f"voices{a.speakers}.json"
        print(file.name, folder, flush=True)
        x = None
        if a.phase in ["all", "asr"] and not wf.exists():
            x = decode_audio(str(file))
            save(wf, recognize(x, folder))
        if a.phase in ["all", "voices"] and not vf.exists():
            if x is None:
                x = decode_audio(str(file))
            save(vf, [[0, len(x) / 16000, 0]] if a.speakers == 1 else diarize(x))
        if a.phase in ["all", "render"]:
            from render import render

            words = (
                load(folder / "checked.json")
                if (folder / "checked.json").exists()
                else load(wf)
            )
            turns = render(
                file,
                a.out,
                words,
                load(vf),
                load(a.names) if a.names else {},
                load(a.spellings) if a.spellings else {},
            )
            save(
                folder / "review-gaps.json",
                [[w[1], v[0]] for w, v in zip(words, words[1:]) if v[0] - w[1] > 5],
            )
            print("Rendered", len(turns), "turns", file.stem, flush=True)
    if a.phase == "render":
        from reader import build

        build(a.out, a.files)


if __name__ == "__main__":
    main()
