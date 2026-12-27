# Whisp

Local voice dictation for macOS. Hold Option, speak, let go, and your words are pasted
wherever your cursor is. It understands Egyptian Arabic mixed with English. Everything is
transcribed on your Mac with [QwenCleo-ASR](https://huggingface.co/mohammedaly22/QwenCleo-ASR),
so your voice never leaves it.

## Setup

You need a Mac and [uv](https://docs.astral.sh/uv/).

```sh
git clone git@github.com:ahmedhosssam/whisp.git
cd whisp
uv run whisp
```

A waveform icon appears in the menu bar. The first launch takes longer, because it downloads
the speech model (about 2.2 GB).

Whisp needs two permissions in **System Settings > Privacy & Security**. Until Whisp is
packaged as its own app, macOS gives them to the terminal you start it from:

- **Accessibility**, to notice the Option key and to paste
- **Microphone**, to hear you

## Usage

1. Put your cursor where you want the text.
2. Hold **Option** for half a second. A popup appears in the top-right corner.
3. Speak. The drop in the popup moves with your voice.
4. Let go. The text is pasted at your cursor.

To discard a recording, press any other key or click before letting go. To close Whisp,
choose **Quit** from its menu.

Pasting goes through the clipboard, so it replaces whatever you had copied.

## Settings

Edit these in the code, then quit and start Whisp again.

| Setting | File | What it does |
|---|---|---|
| `HOLD_SECONDS` | `src/whisp/hotkey.py` | How long to hold Option before recording starts |
| `REST`, `SWELL`, `LOBES` | `src/whisp/ink.py` | The size and stretch of the drop in the popup |

## Other commands

```sh
uv run dictate            # record in the terminal until Ctrl+C, then print the text
uv run transcribe <file>  # transcribe an audio or video file
```

## If something goes wrong

Whisp runs in the background, so its errors are hidden. To see them, quit Whisp and run it in
the terminal:

```sh
uv run python -m whisp.menu_bar
```

## How it works

| File | What it does |
|---|---|
| `app.py` | Starts Whisp in the background and returns |
| `menu_bar.py` | The menu bar app, which connects everything below |
| `single_instance.py` | Makes sure only one Whisp runs at a time |
| `hotkey.py` | Notices when Option is held on its own |
| `recording.py` | Captures the microphone, in memory only |
| `dictate.py` | Records, then turns the audio into text |
| `paste.py` | Pastes the text at the cursor |
| `popup.py` | The floating window |
| `ink.py` | Draws the animation in the popup |
| `voice_level.py` | Measures how loud and how sharp your voice is, for the animation |
| `transcribe.py` | Transcribes a file |

Built with [transcribe.cpp](https://github.com/handy-computer/transcribe.cpp),
[pywhispercpp](https://github.com/absadiki/pywhispercpp),
[PyObjC](https://github.com/ronaldoussoren/pyobjc), [rumps](https://github.com/jaredks/rumps)
and [sounddevice](https://github.com/spatialaudio/python-sounddevice).
