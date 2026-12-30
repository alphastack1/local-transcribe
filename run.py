"""Bootstrap an isolated CPU runtime and verify model downloads."""

import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
import venv
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = (
    Path(os.getenv("LOCAL_TRANSCRIBE_HOME") or Path.home() / ".local-transcribe")
    .expanduser()
    .resolve()
)
ENV = BASE / ("venv-%s.%s" % sys.version_info[:2])
PY = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
MODELS = BASE / "models"
HF = "https://huggingface.co/Systran/faster-whisper-medium/resolve/main/"
GH = "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
FILES = {
    "config.json": "3622A2DDC41EC0E0FD4E68C13C6830F03B90C38D89AAAD184DE02C8C642CF807",
    "tokenizer.json": "FB7B63191E9BB045082C79FD742A3106A12C99513AB30DF4A0D47FA6CB6FD0AB",
    "vocabulary.txt": "34CE3FE1C5041027B3F8D42912270993F986DBC4BB34CF27F951E34A1E453913",
    "model.bin": "9B45E1009DCC4AB601EFF815B61D80E60CE3FD8C74C1A14F4A282258286B51AE",
}
SEG = "220AD67CA923BEF2FA91F2390C786097BF305BCEB5E261D4AF67B38E938E1079"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest().upper()


def download_weights(url, out):
    size, step = 1527906378, 16 * 1024**2
    with out.open("wb") as dest:
        dest.truncate(size)

    def part(start):
        end = min(start + step, size) - 1
        req = urllib.request.Request(url, headers={"Range": f"bytes={start}-{end}"})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=90) as src:
                    if (
                        src.headers.get("Content-Range")
                        != f"bytes {start}-{end}/{size}"
                    ):
                        raise ValueError("Server did not supply requested byte range")
                    data = src.read(step + 1)
                    if len(data) != end - start + 1:
                        raise OSError("Short download")
                with out.open("r+b") as dest:
                    dest.seek(start)
                    dest.write(data)
                return
            except OSError:
                if attempt == 3:
                    raise
                time.sleep(2**attempt)

    with ThreadPoolExecutor(4) as workers:
        for i, _ in enumerate(workers.map(part, range(0, size, step)), 1):
            if i % 10 == 0:
                print(i * 16, "MiB downloaded", flush=True)


def fetch(path, url, expected, archive=False):
    if path.exists() and digest(path) == expected:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    print("Downloading", path.name, flush=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        out = Path(tmp) / "download"
        if path.name == "model.bin":
            download_weights(url, out)
        else:
            with (
                urllib.request.urlopen(url, timeout=180) as src,
                out.open("wb") as dest,
            ):
                shutil.copyfileobj(src, dest, 1024**2)
        if archive:
            if (
                digest(out)
                != "24615EE884C897D9D2BA09BB4D30DA6BB1B15E685065962DB5B02E76E4996488"
            ):
                raise ValueError("Unexpected segmentation archive")
            with tarfile.open(out, "r:bz2") as tf:
                (model,) = [
                    m for m in tf if m.isfile() and m.name.endswith("/model.onnx")
                ]
                out = Path(tmp) / "model"
                with tf.extractfile(model) as src, out.open("wb") as dest:
                    shutil.copyfileobj(src, dest)
        if digest(out) != expected:
            raise ValueError(f"Checksum mismatch for {path.name}")
        out.replace(path)


def setup():
    if sys.version_info[:2] not in [(3, 11), (3, 12)]:
        sys.exit("Please run with Python 3.11 or 3.12 (64 bit).")
    requirements = ROOT / "requirements.txt"
    marker = ENV / "installed"
    if (
        not PY.exists()
        or not marker.exists()
        or marker.read_text() != digest(requirements)
    ):
        venv.create(ENV, with_pip=True)
        subprocess.run(
            [
                str(PY),
                "-m",
                "pip",
                "install",
                "--only-binary=:all:",
                "-r",
                str(requirements),
            ],
            check=True,
        )
        subprocess.run(
            [str(PY), "-c", "import faster_whisper, sherpa_onnx"], check=True
        )
        marker.write_text(digest(requirements))
    fetch(
        MODELS / "speaker.onnx",
        GH
        + "speaker-recongition-models/3dspeaker_speech_campplus_sv_en_voxceleb_16k.onnx",
        "98DAF9BCF1C8ABF3DB374FEC4C27A5EDA7C58705BB3F180D057B085A72A88BB5",
    )
    fetch(
        MODELS / "segment.onnx",
        GH
        + "speaker-segmentation-models/sherpa-onnx-pyannote-segmentation-3-0.tar.bz2",
        SEG,
        True,
    )
    for name, checksum in FILES.items():
        fetch(MODELS / "medium" / name, HF + name + "?download=true", checksum)


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or args == ["--help"]:
        sys.exit(
            "Usage: python run.py --setup-only OR python run.py --out notes [--speakers 2] recording.mp4"
        )
    setup()
    print("Models ready at", MODELS, flush=True)
    if args != ["--setup-only"]:
        sys.exit(
            subprocess.call(
                [
                    str(PY),
                    "-X",
                    "utf8",
                    "-u",
                    str(ROOT / "scripts/transcribe.py"),
                    "--models",
                    str(MODELS),
                    *args,
                ]
            )
        )
