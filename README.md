# Troy AI Voice Assistant

Troy is a macOS-focused personal assistant built with Python and Flask. It supports voice input, spoken responses, AI-assisted questions, quick website navigation, and desktop automation commands.

![Troy assistant interface](docs/troy-assistant.png)

## Features

- Browser-based voice and text interface
- Speech recognition and macOS text-to-speech
- Hugging Face chat-completion integration
- Quick commands for opening websites
- macOS automation for closing supported apps and browser tabs
- Recent-command transcript

## Tech Stack

Python, Flask, JavaScript, Web Speech API, Hugging Face API, AppleScript

## Run Locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Add your Hugging Face token to `.env`, then run:

```bash
PORT=5050 python app.py
```

Open `http://127.0.0.1:5050/?v=mac-voice`.

## Security

The local `.env` file is ignored by Git. Never commit API tokens.

