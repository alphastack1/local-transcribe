# Local Transcribe

A Codex skill and standalone Python command for turning a recording into a speaker-tagged transcript you can click through. Speech recognition and speaker clustering run on your computer. No transcription account, API key, GPU or separate FFmpeg installation required.

## Start here

Install **64-bit Python 3.11 or 3.12** with pip and venv. Allow several GB of free space and internet access for first setup. Use a machine with at least 8 GB RAM for short recordings, preferably 16 GB for longer calls. Long files are decoded into memory.

For Codex, clone the repository into your skills folder and start a new chat.

Windows PowerShell

    git clone https://github.com/alphastack1/local-transcribe.git "$HOME\.codex\skills\local-transcribe"

macOS or Linux

    git clone https://github.com/alphastack1/local-transcribe.git "$HOME/.codex/skills/local-transcribe"

Then ask **“Use $local-transcribe on this recording. There are two speakers. Give me the decisions and action items with timestamps.”** Include the path to your file.

## Use without Codex

In the cloned directory, run the following with your Python command (py -3.12 on Windows or python3.12 on Unix). Quote paths with spaces.

    python run.py --out "../notes" --speakers 2 "interview.mp4"

First use creates an isolated environment, installs Python wheels and fetches checksum-verified weights into ~/.local-transcribe/models. Set LOCAL_TRANSCRIBE_HOME to change the cache location. To prepare before going offline, run:

    python run.py --setup-only

The same environment and models work offline after setup. Rerun after a network failure. Completed model files are reused. Avoid simultaneous first installs into the same cache. Removing the cache removes the runtime and models. Keep your recordings and notes outside it.

- **Listen.html** lets you search, filter speakers and jump to the original audio. If playback is blocked, choose Locate audio. Playback depends on your browser’s codec support.
- **TXT and JSON** contain the timestamped transcript and automatic speaker labels for each recording.
- **work/** keeps word timings, speaker segments and completed chunks. Keep it for resume and corrections. Use a fresh output folder per meeting to avoid replacing results with the same name.
- **Recaps** are written by the assistant if requested. The command itself produces transcripts only.

## Options

Omit --speakers to estimate, or use --speakers 1 for a solo recording. Add --language auto for detection or a language code such as es. Add --terms "example, project name" for vocabulary hints. Use the same settings when resuming. Pass several filenames last for a combined player.

To rename speakers, check their turns first. For interview.mp4 create a private names.json containing:

    {"interview":{"0":"Host","1":"Guest"}}

    python run.py --out "../notes" --speakers 2 --phase render --names "../names.json" "interview.mp4"

IDs may change between files. Short clips, noise and interruptions can confuse the labels. A missing audio track cannot be reconstructed. Check the original before relying on the transcript. For a multitrack file, export a mix of the desired streams first.

## Privacy and compatibility

The CLI processes the file locally. The player embeds the transcript and local file paths. Treat all outputs as private. Asking an online assistant to read or summarize them puts that text in its context. Use the standalone CLI for fully offline use after setup.

Tested on Windows x64 with Python 3.12 on CPU. Linux and macOS use the same launcher but have not been tested here. Installation requires compatible binary wheels for your OS and architecture. If Python reports no matching distribution, check your interpreter version and architecture. If a checksum fails, stop and check for an upstream update.

## Components

[faster-whisper](https://github.com/SYSTRAN/faster-whisper) with [Whisper medium](https://huggingface.co/Systran/faster-whisper-medium), PyAV and [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) with pyannote segmentation 3.0 and 3D-Speaker CAM++ embeddings. Dependencies and models retain their respective terms. Weights are fetched from their hosts and are excluded from this repository.
