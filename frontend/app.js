const SUPABASE_URL = "https://wdngisqlpmknyvqgbueo.supabase.co";
const SUPABASE_ANON_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Indkbmdpc3FscG1rbnl2cWdidWVvIiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODYxODAzMjAsImV4cCI6MjEwMTc1NjMyMH0.kfBrDYTdp3Y8EXLq356RhnnvtH_H4asHpyD2Y-X45K0";
const supabaseClient = window.supabase.createClient(SUPABASE_URL, SUPABASE_ANON_KEY);
const API = "http://127.0.0.1:8000";

let session = null;
let allCharacters = [];
let selectedSessionCharacterIds = [];
let uploadedAvatarUrl = null;

// ---------- AUTH ----------

async function handleSignUp() {
  const email = document.getElementById("authEmail").value;
  const password = document.getElementById("authPassword").value;
  const { error } = await supabaseClient.auth.signUp({ email, password });
  if (error) { showAuthError(error.message); return; }
  showAuthError("Account created! Click Sign In.");
}

async function handleSignIn() {
  const email = document.getElementById("authEmail").value;
  const password = document.getElementById("authPassword").value;
  const { data, error } = await supabaseClient.auth.signInWithPassword({ email, password });
  if (error) { showAuthError(error.message); return; }
  session = data.session;
  enterLibrary();
}

async function handleSignOut() {
  await supabaseClient.auth.signOut();
  session = null;
  document.getElementById("view-library").style.display = "none";
  document.getElementById("view-auth").style.display = "flex";
}

function showAuthError(msg) {
  document.getElementById("authError").textContent = msg;
}

function enterLibrary() {
  document.getElementById("view-auth").style.display = "none";
  document.getElementById("view-library").style.display = "block";
  document.getElementById("userEmail").textContent = session.user.email;
  loadCharacters();
  loadSessions();
}

function authHeaders(isJson = true) {
  const headers = { "Authorization": `Bearer ${session.access_token}` };
  if (isJson) headers["Content-Type"] = "application/json";
  return headers;
}

// ---------- CHARACTERS ----------

async function loadCharacters() {
  const res = await fetch(`${API}/characters/`, { headers: authHeaders() });
  allCharacters = await res.json();
  const grid = document.getElementById("characterGrid");
  grid.innerHTML = "";
  if (allCharacters.length === 0) {
    grid.innerHTML = `<p style="color:#a89474; font-style:italic;">No characters yet. Create your first one.</p>`;
    return;
  }
  allCharacters.forEach(c => {
    const card = document.createElement("div");
    card.className = "character-card";
    card.innerHTML = `
      <img src="${c.avatar_url || ''}" alt="${c.name}" onerror="this.style.opacity=0.3" />
      <div class="char-name">${c.name}</div>
      <div class="char-trait">${(c.personality || '').slice(0, 30)}</div>
    `;
    grid.appendChild(card);
  });
}

function openCharacterModal() {
  document.getElementById("modal-character").style.display = "flex";
}
function closeCharacterModal() {
  document.getElementById("modal-character").style.display = "none";
  document.getElementById("charName").value = "";
  document.getElementById("charPersonality").value = "";
  document.getElementById("charStyle").value = "";
  document.getElementById("charBackstory").value = "";
  document.getElementById("avatarPreview").style.display = "none";
  document.getElementById("avatarUpload").value = "";
  uploadedAvatarUrl = null;
  document.getElementById("charError").textContent = "";
}

function toggleAvatarMode() {
  const mode = document.querySelector('input[name="avatarMode"]:checked').value;
  document.getElementById("avatarUpload").style.display = mode === "upload" ? "block" : "none";
}

function previewUpload() {
  const file = document.getElementById("avatarUpload").files[0];
  if (!file) return;
  const preview = document.getElementById("avatarPreview");
  preview.src = URL.createObjectURL(file);
  preview.style.display = "block";
}

async function submitCharacter() {
  const name = document.getElementById("charName").value.trim();
  const personality = document.getElementById("charPersonality").value.trim();
  if (!name || !personality) {
    document.getElementById("charError").textContent = "Name and personality are required.";
    return;
  }

  const mode = document.querySelector('input[name="avatarMode"]:checked').value;
  let avatar_url = null;

  if (mode === "upload") {
    const file = document.getElementById("avatarUpload").files[0];
    if (file) {
      const formData = new FormData();
      formData.append("file", file);
      const uploadRes = await fetch(`${API}/characters/upload-avatar`, {
        method: "POST",
        headers: authHeaders(false),
        body: formData,
      });
      if (uploadRes.ok) {
        const uploadData = await uploadRes.json();
        avatar_url = uploadData.avatar_url;
      }
    }
  }

  const body = {
    name,
    personality,
    speaking_style: document.getElementById("charStyle").value || null,
    backstory: document.getElementById("charBackstory").value || null,
    avatar_url,
  };

  const res = await fetch(`${API}/characters/`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(body),
  });

  if (!res.ok) {
    document.getElementById("charError").textContent = "Error creating character.";
    return;
  }

  closeCharacterModal();
  await loadCharacters();
}

// ---------- SESSIONS ----------

async function loadSessions() {
  const res = await fetch(`${API}/sessions/`, { headers: authHeaders() });
  const sessions = await res.json();
  const list = document.getElementById("sessionList");
  list.innerHTML = "";
  if (sessions.length === 0) {
    list.innerHTML = `<p style="color:#a89474; font-style:italic;">No stories yet. Begin your first one.</p>`;
    return;
  }
  sessions.forEach(s => {
    const card = document.createElement("div");
    card.className = "session-card";
    const avatarsHtml = s.characters.map(c => `<img src="${c.avatar_url || ''}" onerror="this.style.opacity=0.3" />`).join("");
    card.innerHTML = `
      <div class="session-avatars">${avatarsHtml}</div>
      <div class="session-info">
        <div class="session-title">${s.title}</div>
        <div class="session-chars">${s.characters.map(c => c.name).join(", ")}</div>
      </div>
    `;
    card.onclick = () => openStory(s);
    list.appendChild(card);
  });
}

function openSessionModal() {
  const picker = document.getElementById("sessionCharacterPicker");
  picker.innerHTML = "";
  selectedSessionCharacterIds = [];
  allCharacters.forEach(c => {
    const item = document.createElement("div");
    item.className = "picker-item";
    item.innerHTML = `<img src="${c.avatar_url || ''}" onerror="this.style.opacity=0.3" /><div class="picker-name">${c.name}</div>`;
    item.onclick = () => {
      if (selectedSessionCharacterIds.includes(c.id)) {
        selectedSessionCharacterIds = selectedSessionCharacterIds.filter(id => id !== c.id);
        item.classList.remove("selected");
      } else {
        selectedSessionCharacterIds.push(c.id);
        item.classList.add("selected");
      }
    };
    picker.appendChild(item);
  });
  document.getElementById("modal-session").style.display = "flex";
}
function closeSessionModal() {
  document.getElementById("modal-session").style.display = "none";
  document.getElementById("sessTitle").value = "";
  document.getElementById("sessSetting").value = "";
  document.getElementById("sessError").textContent = "";
}

async function submitSession() {
  const title = document.getElementById("sessTitle").value.trim();
  if (!title || selectedSessionCharacterIds.length === 0) {
    document.getElementById("sessError").textContent = "Title and at least one character required.";
    return;
  }
  const body = {
    title,
    setting: document.getElementById("sessSetting").value || null,
    character_ids: selectedSessionCharacterIds,
  };
  const res = await fetch(`${API}/sessions/`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    document.getElementById("sessError").textContent = "Error creating story.";
    return;
  }
  closeSessionModal();
  await loadSessions();
}

// ---------- INIT ----------

(async function init() {
  const { data } = await supabaseClient.auth.getSession();
  if (data.session) {
    session = data.session;
    enterLibrary();
  }
})();

// ---------- STORY VIEW ----------

let activeSessionId = null;
let activeSessionCharacters = [];

async function openStory(sessionSummary) {
  activeSessionId = sessionSummary.id;
  activeSessionCharacters = sessionSummary.characters;

  document.getElementById("view-library").style.display = "none";
  document.getElementById("view-story").style.display = "flex";
  document.getElementById("storyTitle").textContent = sessionSummary.title;

  const select = document.getElementById("targetCharacter");
  select.innerHTML = '<option value="">Auto — let the story decide</option>';
  activeSessionCharacters.forEach(c => {
    const opt = document.createElement("option");
    opt.value = c.id;
    opt.textContent = c.name;
    select.appendChild(opt);
  });

  const log = document.getElementById("storyLog");
  log.innerHTML = "";

  const res = await fetch(`${API}/sessions/${sessionSummary.id}/messages`, { headers: authHeaders() });
  const messages = await res.json();
  messages.forEach(m => renderMessage(m));
  log.scrollTop = log.scrollHeight;
}

function exitStory() {
  document.getElementById("view-story").style.display = "none";
  document.getElementById("view-library").style.display = "block";
  activeSessionId = null;
  loadSessions();
}

function renderMessage(m) {
  const log = document.getElementById("storyLog");

  if (m.speaker_type === "narrator") {
    const div = document.createElement("div");
    div.className = "narrator-block";
    div.textContent = m.content;
    log.appendChild(div);
    return;
  }

  const isUser = m.speaker_type === "user";
  const character = !isUser ? activeSessionCharacters.find(c => c.id === m.character_id) : null;
  const name = isUser ? "You" : (character ? character.name : "Unknown");
  const avatar = isUser ? "" : (character ? character.avatar_url : "");

  const row = document.createElement("div");
  row.className = "dialogue-row" + (isUser ? " user-row" : "");
  row.innerHTML = `
    ${!isUser ? `<img class="dialogue-avatar" src="${avatar || ''}" onerror="this.style.opacity=0.3" />` : ""}
    <div class="dialogue-content">
      <div class="dialogue-name">${name}</div>
      <div class="dialogue-bubble">${m.content}</div>
    </div>
  `;
  log.appendChild(row);
}

async function sendMessage() {
  const input = document.getElementById("chatInput");
  const content = input.value.trim();
  const advancePlot = document.getElementById("advancePlotCheckbox").checked;

  if (!content && !advancePlot) return;

  if (content) {
    renderMessage({ speaker_type: "user", content });
  }
  input.value = "";
  document.getElementById("plotSuggestion").style.display = "none";
  document.getElementById("advancePlotCheckbox").checked = false;

  const targetId = document.getElementById("targetCharacter").value;

  const body = {
    session_id: activeSessionId,
    content,
    character_id: targetId ? parseInt(targetId) : null,
    advance_plot: advancePlot,
  };

  const res = await fetch(`${API}/chat/`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(body),
  });

  if (!res.ok) { alert("Error sending message: " + await res.text()); return; }
  const data = await res.json();

  if (data.narrator_beat) renderMessage(data.narrator_beat);
  data.character_replies.forEach(r => renderMessage(r));

  if (data.suggest_plot_advance) {
    document.getElementById("plotSuggestion").style.display = "flex";
  }

  const log = document.getElementById("storyLog");
  log.scrollTop = log.scrollHeight;
}

function triggerAdvancePlot() {
  document.getElementById("advancePlotCheckbox").checked = true;
  document.getElementById("plotSuggestion").style.display = "none";
  document.getElementById("chatInput").focus();
}

document.getElementById("chatInput")?.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});