const chatLog = document.querySelector("#chatLog");
const chatForm = document.querySelector("#chatForm");
const messageInput = document.querySelector("#messageInput");
const sendButton = document.querySelector("#sendButton");
const voiceToggle = document.querySelector("#voiceToggle");
let stopSpeech = document.querySelector("#stopSpeech");
const testVoice = document.querySelector("#testVoice");
const voiceState = document.querySelector("#voiceState");
const lastHeard = document.querySelector("#lastHeard");
let recognitionActive = false;
let voiceModeEnabled = false;
let speechInProgress = false;
let recognition = null;
let sendQueue = Promise.resolve();

const catIcon = `
  <svg class="cat-icon" viewBox="0 0 64 64" aria-hidden="true">
    <path d="M13 29 18 9l13 12h2L46 9l5 20v11c0 12-8 19-19 19S13 52 13 40V29Z"></path>
    <path d="M23 35h.01M41 35h.01"></path>
    <path d="M29 42h6l-3 4-3-4Z"></path>
    <path d="M25 48c3 3 11 3 14 0"></path>
    <path d="M17 42H5M18 48H7M47 42h12M46 48h11"></path>
  </svg>
`;

function ensureStopSpeechButton() {
  if (stopSpeech) return stopSpeech;

  const actions = document.querySelector(".header-actions") || document.querySelector(".chat-header");
  if (!actions) return null;

  stopSpeech = document.createElement("button");
  stopSpeech.className = "icon-button";
  stopSpeech.id = "stopSpeech";
  stopSpeech.type = "button";
  stopSpeech.title = "Stop speaking";
  stopSpeech.setAttribute("aria-label", "Stop speaking");
  stopSpeech.innerHTML = `
    <svg aria-hidden="true" viewBox="0 0 24 24">
      <rect x="7" y="7" width="10" height="10" rx="1"></rect>
    </svg>
  `;

  actions.insertBefore(stopSpeech, voiceToggle);
  return stopSpeech;
}

function addMessage(role, text) {
  const article = document.createElement("article");
  article.className = `message ${role}`;

  const avatar = document.createElement("span");
  avatar.className = "avatar";
  if (role === "user") {
    avatar.textContent = "You";
  } else {
    avatar.innerHTML = catIcon;
  }

  const bubble = document.createElement("div");
  const paragraph = document.createElement("p");
  paragraph.textContent = text;
  bubble.append(paragraph);
  article.append(avatar, bubble);
  chatLog.append(article);
  chatLog.scrollTop = chatLog.scrollHeight;
}

function setAssistantState(state, detail = "") {
  if (voiceState) voiceState.textContent = state;
  if (lastHeard && detail) lastHeard.textContent = detail;
}

async function speak(text) {
  speechInProgress = true;
  if (recognitionActive && recognition) recognition.stop();
  setAssistantState("Speaking...", text);

  try {
    await fetch("/api/say", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
  } catch (error) {
    speechInProgress = false;
    setAssistantState("Could not speak", "The Mac voice command did not start.");
    if (voiceModeEnabled) window.setTimeout(startVoiceMode, 250);
    return;
  }

  const estimatedMs = Math.min(12000, Math.max(1200, text.length * 55));
  window.setTimeout(() => {
    speechInProgress = false;
    if (voiceModeEnabled) {
      setAssistantState("Listening...", "Say your next command.");
      startVoiceMode();
    } else {
      setAssistantState("Tap Troy to start listening.", text);
    }
  }, estimatedMs);
}

async function performSendMessage(message) {
  const cleanMessage = message.trim();
  if (!cleanMessage) return;

  fetch("/api/stop-speaking", { method: "POST" }).catch(() => {});
  addMessage("user", cleanMessage);
  setAssistantState("Thinking...", `You said: ${cleanMessage}`);
  messageInput.value = "";
  sendButton.disabled = true;
  sendButton.textContent = "Thinking";

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: cleanMessage }),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok && !data.reply) {
      throw new Error(`Server returned ${response.status}`);
    }
    addMessage("assistant", data.reply || "I did not get a reply.");
    setAssistantState(voiceModeEnabled ? "Listening..." : "Tap Troy to start listening.", data.reply || "I did not get a reply.");
    speak(data.reply || "");
  } catch (error) {
    addMessage("assistant", `Connection problem: ${error.message}`);
    setAssistantState("Connection problem", error.message);
  } finally {
    sendButton.disabled = false;
    sendButton.textContent = "Send";
  }
}

function sendMessage(message) {
  sendQueue = sendQueue.then(() => performSendMessage(message));
  return sendQueue;
}

chatForm.addEventListener("submit", (event) => {
  event.preventDefault();
  sendMessage(messageInput.value);
});

ensureStopSpeechButton()?.addEventListener("click", () => {
  fetch("/api/stop-speaking", { method: "POST" }).catch(() => {});
  speechInProgress = false;
  setAssistantState(voiceModeEnabled ? "Listening..." : "Speech stopped", "Troy stopped speaking.");
  if (voiceModeEnabled) window.setTimeout(startVoiceMode, 250);
});

testVoice?.addEventListener("click", () => {
  speak("Troy voice test. If you can hear this, speech is working.");
});

document.querySelectorAll("[data-command]").forEach((button) => {
  button.addEventListener("click", () => sendMessage(button.dataset.command));
});

messageInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    chatForm.requestSubmit();
  }
});

function createRecognition() {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Recognition) {
    addMessage("assistant", "Voice input is not available in this browser.");
    setAssistantState("Voice unavailable", "Try opening Troy in Chrome for voice mode.");
    return null;
  }

  const nextRecognition = new Recognition();
  nextRecognition.lang = "en-US";
  nextRecognition.interimResults = false;
  nextRecognition.continuous = true;
  nextRecognition.maxAlternatives = 1;

  nextRecognition.onstart = () => {
    recognitionActive = true;
    voiceToggle.classList.add("listening");
    voiceToggle.setAttribute("title", "Stop voice mode");
    voiceToggle.setAttribute("aria-label", "Stop voice mode");
    setAssistantState("Listening...", "Say a command or ask a question.");
  };

  nextRecognition.onresult = (event) => {
    for (let index = event.resultIndex; index < event.results.length; index += 1) {
      if (!event.results[index].isFinal) continue;
      const transcript = event.results[index][0].transcript.trim();
      if (!transcript) continue;
      messageInput.value = transcript;
      setAssistantState("Heard you", transcript);
      sendMessage(transcript);
    }
  };

  nextRecognition.onerror = (event) => {
    const messages = {
      "not-allowed": "Microphone permission is blocked. Allow microphone access for 127.0.0.1 in the browser, then try again.",
      "service-not-allowed": "This browser is blocking speech recognition. Try opening the app in Chrome.",
      "no-speech": "I did not hear speech. Click the mic, speak right away, and keep the tab active.",
      "audio-capture": "No microphone was found. Check your Mac microphone input.",
      network: "Speech recognition needs an internet connection and could not reach the service.",
    };
    addMessage("assistant", messages[event.error] || `Voice input stopped: ${event.error || "unknown error"}.`);
    setAssistantState("Voice issue", messages[event.error] || `Voice input stopped: ${event.error || "unknown error"}.`);
    if (event.error === "not-allowed" || event.error === "service-not-allowed") {
      voiceModeEnabled = false;
    }
  };

  nextRecognition.onend = () => {
    recognitionActive = false;
    if (voiceModeEnabled && !speechInProgress) {
      window.setTimeout(startVoiceMode, 350);
    } else {
      voiceToggle.classList.remove("listening");
      voiceToggle.setAttribute("title", "Start voice mode");
      voiceToggle.setAttribute("aria-label", "Start voice mode");
    }
  };

  return nextRecognition;
}

function startVoiceMode() {
  if (recognitionActive) return;
  recognition = createRecognition();
  if (!recognition) return;

  try {
    recognition.start();
  } catch (error) {
    recognitionActive = false;
    voiceToggle.classList.remove("listening");
    addMessage("assistant", `Voice input could not start: ${error.message}`);
    setAssistantState("Voice could not start", error.message);
  }
}

function stopVoiceMode() {
  voiceModeEnabled = false;
  if (recognition) recognition.stop();
  recognitionActive = false;
  voiceToggle.classList.remove("listening");
  voiceToggle.setAttribute("title", "Start voice mode");
  voiceToggle.setAttribute("aria-label", "Start voice mode");
  setAssistantState("Voice mode off", "Tap Troy when you want me to listen again.");
}

voiceToggle.addEventListener("click", () => {
  if (voiceModeEnabled) {
    stopVoiceMode();
    addMessage("assistant", "Voice mode off.");
    return;
  }

  voiceModeEnabled = true;
  addMessage("assistant", "Voice mode on. Speak a command anytime. Click the mic again to stop.");
  setAssistantState("Starting voice mode...", "Allow microphone access if the browser asks.");
  startVoiceMode();
});
