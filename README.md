# Local Transcribe

Turn a recording into a searchable transcript. Filter by speaker, then click any line to hear it in the original audio.

Runs on your CPU as a **Codex skill** or a **standalone Python command**. After the first download, transcription works offline.

![Local Transcribe showing two matches for “entrance” in a sample design review. The second speaker’s line is selected.](assets/reader.png)

## Use with Codex

Clone into your [personal skills directory](https://developers.openai.com/codex/skills/). This command works in PowerShell, Bash and Zsh.

```sh
git clone https://github.com/alphastack1/local-transcribe.git "$HOME/.agents/skills/local-transcribe"
```

In a new chat, attach a recording or give its path. Try this prompt.

> Use $local-transcribe on this interview. Who agreed to build the prototype, and by when? Link me to the transcript and include timestamps.

## Run from the terminal

Run this from the cloned folder. Both workflows require **64-bit Python 3.11 or 3.12** with pip and venv.

```sh
python run.py --out "../notes" --speakers 2 "../interview.mp4"
```

Open **`../notes/Listen.html`** in your browser. The same folder contains a readable text transcript and JSON with speaker labels and timestamps. Keep the original recording for playback.

First run installs an isolated runtime and verifies about 1.6 GB of model files. Run `python run.py --setup-only` to prepare ahead of time, or `python run.py --help` to see the options.

<details>
<summary>Speaker names, languages and interrupted runs</summary>

- Omit `--speakers` to estimate the count. Use `--speakers 1` for a solo recording.
- English is the default. Use `--language auto` for detection or `--terms "Acme, Q3"` for vocabulary hints.
- Pass multiple files with distinct base names to search them together. Repeat the command to resume from completed chunks in `work/`.
- If you move the recording, choose **Locate audio** in the reader. Playback depends on browser codec support.

Speaker numbers belong to each recording. Check them against the audio before assigning names. For `interview.mp4`, save this mapping in `../names.json`:

```json
{"interview": {"0": "Maya Chen", "1": "Leo Park"}}
```

Rebuild the transcript and player from the cached results:

```sh
python run.py --out "../notes" --speakers 2 --phase render --names "../names.json" "../interview.mp4"
```

</details>

## Privacy

The CLI processes media locally. The HTML reader embeds transcript text and local file paths. If you ask an online assistant to summarize a transcript, the text it reads enters that conversation. For offline-only work, use the CLI after setup.

Tested on Windows x64 with Python 3.12. Other platforms require compatible binary wheels. Models and runtime live in `~/.local-transcribe` unless you set `LOCAL_TRANSCRIBE_HOME`.

Built with [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [Whisper medium](https://huggingface.co/Systran/faster-whisper-medium), [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) and [PyAV](https://pyav.org/).
