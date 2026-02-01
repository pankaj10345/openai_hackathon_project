const state = {
  sessionId: null,
  recognition: null,
  micOn: false,
  cameraStream: null
};

const byId = (id) => document.getElementById(id);

const sliderIds = ["valence", "arousal", "confusion", "frustration", "engagement", "confidence"];

sliderIds.forEach((id) => {
  const slider = byId(id);
  const output = byId(`${id}-val`);
  slider.addEventListener("input", () => {
    output.textContent = Number(slider.value).toFixed(1);
  });
});

const statusDot = byId("status-dot");
const statusText = byId("status-text");

function setStatus(text, mode) {
  statusText.textContent = text;
  statusDot.classList.remove("idle", "live");
  statusDot.classList.add(mode);
}

function setMicStatus(text) {
  byId("mic-status").textContent = text;
}

function setCamStatus(text) {
  byId("cam-status").textContent = text;
}

async function api(path, payload) {
  const options = payload
    ? {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      }
    : undefined;
  const response = await fetch(path, options);
  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || "Request failed");
  }
  return response.json();
}

function buildEmotion() {
  return sliderIds.reduce((acc, id) => {
    acc[id] = Number(byId(id).value);
    return acc;
  }, {});
}

function renderReasoning(steps) {
  const list = byId("reasoning-steps");
  list.innerHTML = "";
  if (!steps || steps.length === 0) {
    list.innerHTML = "<li>No reasoning steps.</li>";
    return;
  }
  steps.forEach((step) => {
    const li = document.createElement("li");
    li.textContent = `${step.id}: ${step.text}`;
    list.appendChild(li);
  });
}

function renderOutput(data) {
  byId("action").textContent = data.action || "—";
  byId("intent").textContent = data.intent_label
    ? `${data.intent_label} (${(data.intent_confidence || 0).toFixed(2)})`
    : "—";
  byId("memory").textContent = data.memory_context || "—";
  byId("pivot").textContent = data.soft_pivot || "—";
  byId("tutor-response").textContent = data.tutor_response?.response_text || "—";
  byId("peer-message").textContent = data.peer_message || "No peer message.";
  byId("logic-trace").textContent = JSON.stringify(data.tutor_response?.logic_trace || {}, null, 2);
  renderReasoning(data.tutor_response?.reasoning_steps || []);

  const metrics = data.metrics || {};
  byId("metric-reasoning").textContent = (metrics.reasoning_to_answer_ratio || 0).toFixed(2);
  byId("metric-gap").textContent = (metrics.gap_clarification_rate || 0).toFixed(2);
  byId("metric-socratic").textContent = (metrics.socratic_purity || 0).toFixed(2);
  byId("metric-frustration").textContent = `${metrics.frustration_resolution_rate || 0} / ${
    metrics.total_high_frustration || 0
  }`;
}

async function refreshMemory() {
  if (!state.sessionId) return;
  const memory = await fetch(`/memory/preview?session_id=${state.sessionId}`).then((res) => res.json());
  byId("memory-preview").textContent = JSON.stringify(memory, null, 2);
}

byId("start-session").addEventListener("click", async () => {
  try {
    const result = await api("/session/start", { student_id: null });
    state.sessionId = result.session_id;
    byId("session-id").value = state.sessionId;
    setStatus("Live", "live");
  } catch (error) {
    setStatus("Error", "idle");
    alert(error.message);
  }
});

function setupSpeechRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) return null;
  const recognition = new SpeechRecognition();
  recognition.continuous = true;
  recognition.interimResults = true;
  recognition.lang = "en-US";
  return recognition;
}

byId("start-voice").addEventListener("click", async () => {
  if (state.micOn) return;
  if (!state.recognition) {
    state.recognition = setupSpeechRecognition();
  }
  if (!state.recognition) {
    alert("Speech Recognition not supported in this browser. Use Chrome.");
    return;
  }
  let finalTranscript = byId("transcript").value;
  state.recognition.onresult = (event) => {
    let interim = "";
    for (let i = event.resultIndex; i < event.results.length; i += 1) {
      const result = event.results[i];
      if (result.isFinal) {
        finalTranscript += `${result[0].transcript} `;
      } else {
        interim += result[0].transcript;
      }
    }
    byId("transcript").value = `${finalTranscript}${interim}`;
  };
  state.recognition.onend = () => {
    if (state.micOn) {
      state.recognition.start();
    }
  };
  state.recognition.start();
  state.micOn = true;
  setMicStatus("On");
});

byId("stop-voice").addEventListener("click", () => {
  if (!state.recognition) return;
  state.micOn = false;
  state.recognition.stop();
  setMicStatus("Off");
});

byId("start-camera").addEventListener("click", async () => {
  if (state.cameraStream) return;
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
    const video = byId("camera-feed");
    video.srcObject = stream;
    state.cameraStream = stream;
    setCamStatus("On");
  } catch (error) {
    alert("Camera permission denied.");
  }
});

byId("stop-camera").addEventListener("click", () => {
  if (!state.cameraStream) return;
  state.cameraStream.getTracks().forEach((track) => track.stop());
  state.cameraStream = null;
  const video = byId("camera-feed");
  video.srcObject = null;
  setCamStatus("Off");
});

byId("send-turn").addEventListener("click", async () => {
  if (!state.sessionId) {
    alert("Start a session first.");
    return;
  }
  const payload = {
    session_id: state.sessionId,
    transcript: byId("transcript").value,
    emotion: buildEmotion(),
    problem: byId("problem").value,
    context: "",
    include_peer: byId("include-peer").checked,
    student_level: byId("student-level").value
  };
  try {
    const data = await api("/session/event", payload);
    renderOutput(data);
    await refreshMemory();
  } catch (error) {
    alert(error.message);
  }
});

byId("end-session").addEventListener("click", async () => {
  if (!state.sessionId) {
    alert("No session to end.");
    return;
  }
  try {
    const data = await api("/session/end", { session_id: state.sessionId });
    setStatus("Ended", "idle");
    if (data.manage_update) {
      byId("memory-preview").textContent = JSON.stringify(data.manage_update, null, 2);
    }
  } catch (error) {
    alert(error.message);
  }
});
