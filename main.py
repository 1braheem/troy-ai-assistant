import speech_recognition as sr
import webbrowser

import pyttsx3

from app import ask_hugging_face


CYAN = "\033[96m"
RESET = "\033[0m"
TROY_BANNER = """
████████ ██████   ██████  ██    ██
   ██    ██   ██ ██    ██  ██  ██
   ██    ██████  ██    ██   ████
   ██    ██   ██ ██    ██    ██
   ██    ██   ██  ██████     ██

        TROY ASSISTANT
"""


recognizer = sr.Recognizer()
engine = pyttsx3.init()


def speak(text):
    print(text)
    engine.say(text)
    engine.runAndWait()


def ai_process(command):
    response = ask_hugging_face(command)
    speak(response)


def process_command(command):
    command = command.lower()
    if "open google" in command:
        speak("Opening Google.")
        webbrowser.open("https://google.com")
    elif "open facebook" in command:
        speak("Opening Facebook.")
        webbrowser.open("https://facebook.com")
    elif "open youtube" in command:
        speak("Opening YouTube.")
        webbrowser.open("https://youtube.com")
    elif "open linkedin" in command:
        speak("Opening LinkedIn.")
        webbrowser.open("https://linkedin.com")
    elif "play" in command:
        speak("Opening YouTube.")
        webbrowser.open("https://youtube.com")
    else:
        ai_process(command)


if __name__ == "__main__":
    print(CYAN + TROY_BANNER + RESET)
    speak("Hello, it is me Troy, your personal assistant. How can I help you today?")

    while True:
        try:
            with sr.Microphone() as source:
                print("Listening for wake word...")
                audio = recognizer.listen(source, timeout=3, phrase_time_limit=2)
                word = recognizer.recognize_google(audio)

                if word.lower() == "ibrahim":
                    speak("Yes?")
                    audio = recognizer.listen(source, timeout=5, phrase_time_limit=5)
                    command = recognizer.recognize_google(audio)
                    process_command(command)
        except sr.UnknownValueError:
            print("Sorry, I could not understand the audio.")
        except Exception as exc:
            print("Error:", exc)
