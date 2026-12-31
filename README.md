# Local Transcribe for Codex

Ask Codex about a meeting, interview, or screen recording. **Local Transcribe** runs speech recognition and speaker detection on your computer so Codex can answer in chat with timestamps you can check.

## Install in Codex

Paste this into a local Codex chat with the [skill installer](https://developers.openai.com/codex/skills/) enabled.

```text
$skill-installer Install https://github.com/alphastack1/local-transcribe
The skill is at the repository root. Install it as local-transcribe.
```

You’ll need 64-bit Python 3.11 or 3.12 with pip and venv. The first transcription sets up an isolated runtime and downloads about 1.6 GB of models. If the skill doesn’t appear, restart Codex.

## Ask about a recording

Attach a recording or give Codex its local path. For example, here’s a question about a sample design review.

> Use `$local-transcribe` on “Station design review.wav”. Maya speaks first, then Leo. What did they agree to do, and what’s still open? Include timestamps.

**Example reply**

| Time | What came out of the review |
| --- | --- |
| 00:16 | **Leo** will add the station entrance below the station name and have a prototype ready by Thursday. |
| 00:24 | **Maya** will bring the same six participants back on Friday to test it. |
| 00:30 | **Open question** — Should they also test the prototype offline? |

Already took notes? Ask a follow-up in the same chat.

> Compare that with my notes. Which commitments did I miss?

## Check the original audio

Codex links to a searchable **Listen.html** reader, a plain-text transcript, and JSON. Open the reader to filter by speaker or click a passage to hear it in context. Speaker labels are estimates, especially when people talk over each other.

![The sample design review in Listen.html. A search for “entrance” finds Maya’s observation and Leo’s proposed fix.](assets/reader.png)

**Privacy.** Transcription runs locally. When Codex answers questions, the transcript text it reads becomes part of the conversation. The reader contains the transcript and local file paths. Keep the original recording for playback.

<details>
<summary>Manual install and offline Python usage</summary>

To install the skill manually, run this in PowerShell, Bash, or Zsh.

```sh
git clone https://github.com/alphastack1/local-transcribe.git "$HOME/.agents/skills/local-transcribe"
```

For a fully offline workflow, run `python run.py --setup-only` from the cloned folder while connected. Then disconnect and run the transcription directly.

```sh
python run.py --out "../notes" --speakers 2 "../interview.mp4"
```

Open `../notes/Listen.html`. Use `python run.py --help` for options. The runtime and models live in `~/.local-transcribe` unless you set `LOCAL_TRANSCRIBE_HOME`.

</details>

<details>
<summary>Speaker names, languages, and resuming a recording</summary>

Tell Codex how many people spoke, which language to expect, and any unusual names. If a run stops, ask Codex to resume with the same settings and output folder. Completed chunks are cached in `work/`.

For manual runs, omit `--speakers` to estimate the count. English is the default. Use `--language auto` for detection or `--terms "Acme, Q3"` for vocabulary hints.

### Speaker mapping

Speaker numbers are specific to each recording. After checking the audio for `interview.mp4`, save a mapping in `../names.json`.

```json
{"interview": {"0": "Maya Chen", "1": "Leo Park"}}
```

Rebuild the reader and transcript from cached results.

```sh
python run.py --out "../notes" --speakers 2 --phase render --names "../names.json" "../interview.mp4"
```

</details>

Tested on Windows x64 with Python 3.12. Other platforms require compatible binary wheels.

Built with [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [Whisper medium](https://huggingface.co/Systran/faster-whisper-medium), [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), and [PyAV](https://pyav.org/).
