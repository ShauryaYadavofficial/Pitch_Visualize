"use strict";

// ── DOM refs ────────────────────────────────────────────────────────────────
const form = document.getElementById("generate-form");
const generateBtn = document.getElementById("generate-btn");
const narrativeEl = document.getElementById("narrative");
const styleEl = document.getElementById("style");
const storyboard = document.getElementById("storyboard");
const progressWrap = document.getElementById("progress-wrap");
const progressFill = document.getElementById("progress-fill");
const progressLabel = document.getElementById("progress-label");
const statusMsg = document.getElementById("status-msg");
const errorBanner = document.getElementById("error-banner");
const errorBannerTitle = document.getElementById("error-banner-title");
const errorBannerMsg = document.getElementById("error-banner-msg");
const errorBannerSteps = document.getElementById("error-banner-steps");

// ── state ───────────────────────────────────────────────────────────────────
let totalPanels = 0;
let completedPanels = 0;

// ── progress helpers ─────────────────────────────────────────────────────────
function setProgress(done, total) {
  const pct = total > 0 ? Math.round((done / total) * 100) : 0;
  progressFill.style.width = `${pct}%`;
  progressLabel.textContent =
    done < total
      ? `Generating panel ${done + 1} of ${total}…`
      : `All ${total} panels generated.`;
}

function setStatus(text, success = false) {
  statusMsg.textContent = text;
  statusMsg.className = success ? "success" : "";
}

// ── error banner ─────────────────────────────────────────────────────────────
function showFatalError(message, isApiKey = false) {
  errorBannerTitle.textContent = isApiKey
    ? "API Key Error"
    : "Generation Error";
  errorBannerMsg.textContent = message;
  errorBannerSteps.textContent = isApiKey
    ? [
        "Fix steps:",
        "1. Open the .env file in your project root.",
        "2. Set:  OPENAI_API_KEY=sk-your-actual-key-here",
        "3. Save the file and restart the server.",
        "   (uvicorn app.main:app --reload)",
        "",
        "Get a key at: https://platform.openai.com/api-keys",
      ].join("\n")
    : "";

  errorBanner.classList.remove("hidden");
  storyboard.innerHTML = "";
}

function hideFatalError() {
  errorBanner.classList.add("hidden");
}

// ── panel builders ───────────────────────────────────────────────────────────
function createSkeletonPanel(index) {
  const panel = document.createElement("div");
  panel.className = "panel";
  panel.id = `panel-${index}`;
  panel.innerHTML = `
    <div class="panel-number">Scene ${index + 1}</div>
    <div class="panel-image-wrap"><div class="skeleton"></div></div>
    <div class="panel-body">
      <div class="skeleton-line" style="width:90%"></div>
      <div class="skeleton-line" style="width:70%"></div>
      <div class="skeleton-line" style="width:50%"></div>
    </div>`;
  storyboard.appendChild(panel);
}

function fillPanel(index, segment, prompt, imageUrl) {
  const panel = document.getElementById(`panel-${index}`);
  if (!panel) return;
  panel.innerHTML = `
    <div class="panel-number">Scene ${index + 1}</div>
    <div class="panel-image-wrap">
      <img
        src="${imageUrl}"
        alt="Scene ${index + 1}: ${escapeHtml(segment.slice(0, 60))}"
        loading="lazy"
      />
    </div>
    <div class="panel-body">
      <p class="panel-caption">${escapeHtml(segment)}</p>
      <button class="panel-prompt-toggle" onclick="togglePrompt(this)">
        View AI prompt ▾
      </button>
      <p class="panel-prompt">${escapeHtml(prompt)}</p>
    </div>`;
}

function fillErrorPanel(index, message) {
  const panel = document.getElementById(`panel-${index}`);
  if (!panel) return;
  panel.innerHTML = `
    <div class="panel-number">Scene ${index + 1}</div>
    <div class="panel-error-body">
      <div class="panel-error-icon">⚠️</div>
      <p class="panel-error-msg">${escapeHtml(message)}</p>
    </div>`;
}

// ── toggle prompt visibility ─────────────────────────────────────────────────
window.togglePrompt = function (btn) {
  const prompt = btn.nextElementSibling;
  const isOpen = prompt.classList.toggle("open");
  btn.textContent = isOpen ? "Hide AI prompt ▴" : "View AI prompt ▾";
};

// ── SSE stream ───────────────────────────────────────────────────────────────
async function streamStoryboard(text, style) {
  let response;
  try {
    response = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, style }),
    });
  } catch (networkErr) {
    setStatus("Network error — is the server running?");
    generateBtn.disabled = false;
    generateBtn.textContent = "✦ Generate Storyboard";
    return;
  }

  if (!response.ok) {
    setStatus(`Server error ${response.status}. Please try again.`);
    generateBtn.disabled = false;
    generateBtn.textContent = "✦ Generate Storyboard";
    return;
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let fatalShown = false;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const chunks = buffer.split("\n\n");
    buffer = chunks.pop(); // keep incomplete tail

    for (const chunk of chunks) {
      if (!chunk.startsWith("data: ")) continue;
      let event;
      try {
        event = JSON.parse(chunk.slice(6));
      } catch {
        continue;
      }

      // If we already showed a fatal error, only handle "complete"
      if (fatalShown && event.type !== "complete") continue;

      switch (event.type) {
        case "start":
          totalPanels = event.total;
          completedPanels = 0;
          progressWrap.classList.add("visible");
          setProgress(0, totalPanels);
          setStatus(
            `Breaking narrative into ${totalPanels} scene${totalPanels !== 1 ? "s" : ""}…`
          );
          for (let i = 0; i < totalPanels; i++) createSkeletonPanel(i);
          break;

        case "loading":
          setStatus(
            `Engineering prompt for scene ${event.index + 1} of ${totalPanels}…`
          );
          break;

        case "panel":
          fillPanel(
            event.index,
            event.segment,
            event.prompt,
            event.image_url
          );
          completedPanels++;
          setProgress(completedPanels, totalPanels);
          break;

        case "error": {
          const raw = (event.raw || event.message || "").toLowerCase();
          const isAuthError =
            raw.includes("401") ||
            raw.includes("invalid_api_key") ||
            raw.includes("authentication") ||
            raw.includes("incorrect api key");

          if (isAuthError && !fatalShown) {
            fatalShown = true;
            showFatalError(event.message, true);
          } else if (!isAuthError) {
            fillErrorPanel(event.index, event.message);
          }

          completedPanels++;
          setProgress(completedPanels, totalPanels);
          break;
        }

        case "complete":
          if (!fatalShown) {
            setStatus(
              `✓ Storyboard complete — ${event.total} scene${event.total !== 1 ? "s" : ""} generated.`,
              true
            );
            progressLabel.textContent = "Done!";
          }
          generateBtn.disabled = false;
          generateBtn.textContent = "✦ Generate Again";
          break;
      }
    }
  }
}

// ── form submit ──────────────────────────────────────────────────────────────
form.addEventListener("submit", async (e) => {
  e.preventDefault();

  const text = narrativeEl.value.trim();
  const style = styleEl.value;
  if (!text) return;

  // Reset UI
  hideFatalError();
  storyboard.innerHTML = "";
  progressFill.style.width = "0%";
  progressWrap.classList.remove("visible");
  setStatus("Connecting…");
  generateBtn.disabled = true;
  generateBtn.textContent = "Generating…";

  await streamStoryboard(text, style);
});

// ── utility ──────────────────────────────────────────────────────────────────
function escapeHtml(str) {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}