const BACKEND_URL = window.SHIELD_X_API_URL || "http://127.0.0.1:8000";

const form = document.getElementById("urlForm");
const urlInput = document.getElementById("urlInput");
const checkButton = document.getElementById("checkButton");
const resultElement = document.getElementById("result");

function showResult(message, status = "idle", details = "") {
  resultElement.className = `result result--${status}`;
  resultElement.replaceChildren();

  const title = document.createElement("strong");
  title.textContent = message;
  resultElement.appendChild(title);

  if (details) {
    const description = document.createElement("p");
    description.textContent = details;
    resultElement.appendChild(description);
  }
}

function isValidHttpUrl(value) {
  try {
    const parsed = new URL(value);
    return ["http:", "https:"].includes(parsed.protocol) && Boolean(parsed.hostname);
  } catch {
    return false;
  }
}

async function checkURL(event) {
  event.preventDefault();
  const url = urlInput.value.trim();

  if (!isValidHttpUrl(url)) {
    showResult("Enter a valid HTTP or HTTPS URL.", "error");
    urlInput.focus();
    return;
  }

  checkButton.disabled = true;
  checkButton.textContent = "Checking…";
  showResult("Checking this URL against threat intelligence…", "loading");

  try {
    const response = await fetch(`${BACKEND_URL}/api/v1/check`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });

    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(data.detail || `Request failed (HTTP ${response.status}).`);
    }

    if (data.status === "threat_detected") {
      const threats = Array.isArray(data.threat_types) && data.threat_types.length
        ? `Threat categories: ${data.threat_types.join(", ")}.`
        : "";
      showResult("Known threat detected — do not open this URL.", "danger", threats);
    } else {
      showResult(
        "No known threat detected.",
        "caution",
        data.message || "This result is not a guarantee that the URL is safe."
      );
    }
  } catch (error) {
    showResult(
      error.message || "Unable to check this URL. Please try again.",
      "error"
    );
  } finally {
    checkButton.disabled = false;
    checkButton.textContent = "Check URL";
  }
}

form.addEventListener("submit", checkURL);
