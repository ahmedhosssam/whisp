<div align="center">

<img src="assets/logo.svg" width="128" alt="Whisp's logo, a sound wave">

# Whisp

**Hold Option. Speak. Let go.**<br>
Voice dictation for your Mac, in Egyptian Arabic, English, or a mix of both.

<a href="https://github.com/ahmedhosssam/whisp/releases/latest"><img src="assets/download.svg" height="46" alt="Download for Mac"></a>

[Install](#install) · [Usage](#usage) · [Languages](#languages) · [Microphone](#microphone) · [Troubleshooting](#if-something-goes-wrong)

</div>

Whisp pastes what you say wherever your cursor is, in any app. It understands Egyptian Arabic
mixed with English, and has a faster mode for English alone. Everything is transcribed on your
Mac, so your voice never leaves it.

## Install

You need a Mac with Apple silicon and macOS 14 or later.

1. Download the DMG from the [latest release](https://github.com/ahmedhosssam/whisp/releases/latest),
   open it, and drag Whisp to Applications.
2. Open Whisp. macOS blocks it the first time, because it isn't notarized by Apple. Go to
   **System Settings > Privacy & Security**, scroll down, and click **Open Anyway**.
3. A waveform icon appears in the menu bar. The first launch takes longer, because it downloads
   the speech model (about 2.2 GB). The icon shows how far it is.

Whisp needs two permissions in **System Settings > Privacy & Security**:

- **Accessibility**, to notice the Option key and to paste. macOS asks for it when Whisp opens.
- **Microphone**, to hear you. macOS asks for it the first time you hold Option.

If holding Option still does nothing after you allow it, quit Whisp and open it again.

## Run it from the code

You need [uv](https://docs.astral.sh/uv/).

```sh
git clone git@github.com:ahmedhosssam/whisp.git
cd whisp
uv run whisp
```

Run this way, Whisp gets its permissions through your terminal, so allow the terminal instead.
Only one Whisp runs at a time, so quit the app first.

To make the app and its DMG in `dist`, run `packaging/build.sh`.

## Usage

1. Put your cursor where you want the text.
2. Hold **Option** for half a second. A popup appears in the top-right corner as soon as the
   mic is on.
3. Speak. The drop in the popup moves with your voice.
4. Let go. The text is pasted at your cursor.

Whisp only starts when Option is held on its own. Shortcuts such as Option+Tab or Option+Shift
don't start it, even when they belong to another app.

To discard a recording, press any other key or click before letting go. To close Whisp,
choose **Quit** from its menu.

Pasting goes through the clipboard, so it replaces whatever you had copied.

## Languages

Choose one from **Language** in Whisp's menu. It remembers your choice the next time it starts.

| Language | Model | Download |
|---|---|---|
| Egyptian Arabic, also mixed with English (the default) | [QwenCleo-ASR](https://huggingface.co/mohammedaly22/QwenCleo-ASR) | 2.2 GB |
| English (very fast) | [Whisper base.en](https://huggingface.co/ggerganov/whisper.cpp) | 148 MB |

Each model is downloaded the first time you choose its language. Meanwhile the icon turns into
an arrow with the percentage, and you can keep dictating in the language you were using. If the
download fails, the icon shows **!**. Choose the language again to retry.

## Microphone

Whisp uses the same mic as macOS, which is your headset's mic while one is connected. To use
another one, choose it from **Microphone** in Whisp's menu.

Whisp remembers your choice. While that mic isn't connected, it goes back to the one macOS uses.

The Mac's own mic starts faster than Bluetooth headphones, which need about a second to turn
their mic on.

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

Whisp keeps a log of everything it does in `~/Library/Logs/Whisp/log.txt`: each hold and why it
ended, the mic it used, how long transcribing took, which app the text was pasted into, and
every error or crash.

```sh
open ~/Library/Logs/Whisp/log.txt     # read it
tail -f ~/Library/Logs/Whisp/log.txt  # watch it while you use Whisp
```

The log stays on your Mac, but it includes the text you dictate, so read it before you share it.
It never includes the keys you type. Once it passes 5 MB, the next start moves it to
`log.old.txt`, replacing the one before.

## How it works

| File | What it does |
|---|---|
| `app.py` | Starts Whisp in the background and returns |
| `menu_bar.py` | The menu bar app, which connects everything below |
| `single_instance.py` | Makes sure only one Whisp runs at a time |
| `hotkey.py` | Notices when Option is held on its own |
| `recording.py` | Captures the microphone, in memory only |
| `languages.py` | Lists the languages and the model each one uses |
| `language_menu.py` | Switches languages from the menu |
| `microphones.py` | Finds the mics and remembers which one to use |
| `microphone_menu.py` | Switches mics from the menu |
| `download.py` | Downloads a model, unless it's already there |
| `download_icon.py` | Draws the menu bar icon shown during a download |
| `dictate.py` | Records, then turns the audio into text |
| `paste.py` | Pastes the text at the cursor |
| `popup.py` | The floating window |
| `ink.py` | Draws the animation in the popup |
| `voice_level.py` | Measures how loud and how sharp your voice is, for the animation |
| `transcribe.py` | Transcribes a file |
| `log.py` | Writes the log |

Built with [transcribe.cpp](https://github.com/handy-computer/transcribe.cpp),
[pywhispercpp](https://github.com/absadiki/pywhispercpp),
[PyObjC](https://github.com/ronaldoussoren/pyobjc), [rumps](https://github.com/jaredks/rumps)
and [sounddevice](https://github.com/spatialaudio/python-sounddevice).
