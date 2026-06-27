import os
import re
import subprocess
import webbrowser
from pathlib import Path

import requests
from flask import Flask, jsonify, render_template, request


app = Flask(__name__)

HF_API_URL = "https://router.huggingface.co/v1/chat/completions"
DEFAULT_MODEL = "moonshotai/Kimi-K2-Instruct-0905"

SYSTEM_PROMPT = (
    "You are Troy, a helpful, friendly personal assistant. "
    "Keep answers clear, practical, and conversational."
)

QUICK_LINKS = {
    "google": "https://google.com",
    "facebook": "https://facebook.com",
    "youtube": "https://youtube.com",
    "linkedin": "https://linkedin.com",
    "instagram": "https://instagram.com",
    "chatgpt": "https://chatgpt.com",
    "github": "https://github.com",
    "reddit": "https://reddit.com",
    "twitter": "https://x.com",
    "x": "https://x.com",
    "whatsapp": "https://web.whatsapp.com",
}

CLOSABLE_APPS = {
    "chrome": "Google Chrome",
    "google chrome": "Google Chrome",
    "safari": "Safari",
    "notes": "Notes",
    "calculator": "Calculator",
    "terminal": "Terminal",
}


def load_local_env():
    env_path = Path(".env")
    if not env_path.exists():
        return

    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_local_env()


def get_hf_token():
    return os.getenv("HUGGINGFACE_API_TOKEN") or os.getenv("HF_TOKEN")


def token_is_placeholder(token):
    if not token:
        return True
    placeholders = {
        "paste_your_token_here",
        "hf_your_real_token_here",
        "hf_your_token_here",
    }
    return token.strip() in placeholders


def open_site_from_command(command):
    lowered = command.lower()
    for name, url in QUICK_LINKS.items():
        if f"open {name}" in lowered:
            webbrowser.open(url)
            return f"Opening {name.title()}."

    if lowered.startswith("play"):
        webbrowser.open("https://www.youtube.com")
        return "Opening YouTube so you can choose what to play."

    if lowered.startswith("open "):
        site = lowered.removeprefix("open ").strip()
        site = re.sub(r"\b(website|site|page|app)\b", "", site).strip()
        site = site.replace(" dot ", ".").replace(" ", "")
        site = re.sub(r"[^a-z0-9.-]", "", site)

        if not site:
            return "Tell me which website to open."
        if "." not in site:
            site = f"www.{site}.com"

        url = site if site.startswith(("http://", "https://")) else f"https://{site}"
        webbrowser.open(url)
        return f"Opening {site}."

    return None


def run_applescript(script):
    try:
        subprocess.run(
            ["osascript", "-e", script],
            check=False,
            capture_output=True,
            text=True,
            timeout=3,
        )
        return True
    except subprocess.TimeoutExpired:
        return False


def close_browser_tabs_containing(url_part):
    script = f"""
tell application "Google Chrome"
    if it is running then
        repeat with w in windows
            repeat with t in tabs of w
                if URL of t contains "{url_part}" then close t
            end repeat
        end repeat
    end if
end tell
tell application "Safari"
    if it is running then
        repeat with w in windows
            repeat with t in tabs of w
                if URL of t contains "{url_part}" then close t
            end repeat
        end repeat
    end if
end tell
"""
    return run_applescript(script)


def close_from_command(command):
    lowered = command.lower()
    if not (lowered.startswith("close ") or lowered.startswith("quit ")):
        return None

    for name, url in QUICK_LINKS.items():
        if name in lowered:
            if close_browser_tabs_containing(name):
                return f"Closing {name.title()} tabs."
            return "macOS did not allow the close action yet. Allow Terminal or Python to control your browser in System Settings."

    for phrase, app_name in CLOSABLE_APPS.items():
        if phrase in lowered:
            if run_applescript(f'tell application "{app_name}" to quit'):
                return f"Closing {app_name}."
            return "macOS did not allow the close action yet. Allow Terminal or Python automation in System Settings."

    return "I can close Google, YouTube, LinkedIn, Facebook, Chrome, Safari, Notes, Calculator, or Terminal."


def ask_hugging_face(command):
    token = get_hf_token()
    if token_is_placeholder(token):
        return (
            "AI chat is not connected yet. Add your real token in the terminal, "
            "restart Troy, and I can answer normal questions."
        )

    model = os.getenv("HUGGINGFACE_MODEL", DEFAULT_MODEL)
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": command},
        ],
        "max_tokens": 500,
        "temperature": 0.7,
    }
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    response = requests.post(HF_API_URL, headers=headers, json=payload, timeout=45)
    if response.status_code == 401:
        return "The AI token is not valid yet. Check that it starts with hf_ and restart Troy."
    if response.status_code == 429:
        return "The free AI quota is busy right now. Try again shortly."
    if response.status_code >= 400:
        try:
            error_data = response.json()
            detail = error_data.get("error") or error_data.get("message")
        except ValueError:
            detail = response.text
        if detail:
            return f"The AI service could not answer: {detail}"
        return "The AI service could not answer right now."

    response.raise_for_status()
    data = response.json()
    return data.get("choices", [{}])[0].get("message", {}).get("content", "").strip() or (
        "I did not receive a complete answer. Try again."
    )


def stop_mac_speech():
    subprocess.run(["killall", "say"], check=False, capture_output=True, text=True)


def speak_on_mac(text):
    clean_text = re.sub(r"\s+", " ", text or "").strip()
    if not clean_text:
        return
    stop_mac_speech()
    subprocess.Popen(["say", clean_text[:1200]])


@app.get("/")
def home():
    static_version = int(Path("static/app.js").stat().st_mtime)
    return render_template("index.html", static_version=static_version)


@app.post("/api/chat")
def chat():
    body = request.get_json(silent=True) or {}
    command = (body.get("message") or "").strip()
    if not command:
        return jsonify({"reply": "Tell me what you want Troy to do."}), 400

    shortcut_reply = open_site_from_command(command)
    if shortcut_reply:
        return jsonify({"reply": shortcut_reply, "source": "command"})

    close_reply = close_from_command(command)
    if close_reply:
        return jsonify({"reply": close_reply, "source": "command"})

    try:
        reply = ask_hugging_face(command)
    except requests.RequestException as exc:
        reply = f"The AI service could not answer right now: {exc}"

    return jsonify({"reply": reply, "source": "huggingface"})


@app.post("/api/say")
def say_text():
    body = request.get_json(silent=True) or {}
    text = (body.get("text") or "").strip()
    if not text:
        return jsonify({"ok": False, "error": "No text to speak."}), 400
    speak_on_mac(text)
    return jsonify({"ok": True})


@app.post("/api/stop-speaking")
def stop_speaking():
    stop_mac_speech()
    return jsonify({"ok": True})


@app.get("/api/status")
def status():
    return jsonify(
        {
            "assistantReady": not token_is_placeholder(get_hf_token()),
        }
    )


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG") == "1", port=int(os.getenv("PORT", "5000")))
