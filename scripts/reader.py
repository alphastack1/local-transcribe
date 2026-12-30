import json
import sys
from pathlib import Path


def build(out, files):
    data = []
    for src in files:
        items = json.loads((out / (src.stem + ".json")).read_text(encoding="utf8"))
        data.append({"src": src.resolve().as_uri(), "name": src.name, "items": items})
    encoded = json.dumps(data, ensure_ascii=False).replace("<", r"\u003c")
    doc = Path(__file__).with_name("reader.html").read_text(encoding="utf8")
    (out / "Listen.html").write_text(
        doc.replace("/*MEETINGS*/", encoded), encoding="utf8"
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]), [Path(t) for t in sys.argv[2:]])
