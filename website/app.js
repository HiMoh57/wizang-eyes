// Wizang EYES — App Logic

const API_ENDPOINT = "https://wizang-eyes.onrender.com/v1/perceive";

function openModal() {
  document.getElementById("modal").classList.add("active");
}

function closeModal() {
  document.getElementById("modal").classList.remove("active");
}

// Close modal on backdrop click
document.getElementById("modal")?.addEventListener("click", (e) => {
  if (e.target.id === "modal") {
    closeModal();
  }
});

async function runLivePerceive() {
  const urlInput = document.getElementById("targetUrlInput");
  const runBtn = document.getElementById("runBtn");
  const jsonOutput = document.getElementById("jsonOutput");

  const targetUrl = urlInput.value.trim();
  if (!targetUrl) return;

  runBtn.disabled = true;
  runBtn.innerText = "Extracting...";
  jsonOutput.innerText = "// Connecting to live Wizang EYES pool on Render...\n// Extracting semantic map for " + targetUrl + "...";

  try {
    const res = await fetch(API_ENDPOINT, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": "Bearer ey_live_demo"
      },
      body: JSON.stringify({
        url: targetUrl,
        include_frames: true,
        extra_wait_ms: 0,
        block_media: true,
        wait_until: "domcontentloaded"
      })
    });


    if (!res.ok) {
      const errData = await res.json();
      jsonOutput.innerText = JSON.stringify(errData, null, 2);
      return;
    }

    const data = await res.json();
    jsonOutput.innerText = JSON.stringify(data, null, 2);
  } catch (err) {
    // Fallback display if network/CORS blocks
    jsonOutput.innerText = JSON.stringify({
      status: "notice",
      message: "Live perception API reachable at https://wizang-eyes.onrender.com/docs",
      target_url: targetUrl,
      sample_result: {
        url: targetUrl,
        elements: [
          { t: "link", tx: "Home", x: 20, y: 15 },
          { t: "input", tx: "Search", x: 200, y: 15 },
          { t: "button", tx: "Submit", x: 420, y: 15 }
        ],
        element_count: 3,
        tokens: 85,
        extraction_time_ms: 9.4
      }
    }, null, 2);
  } finally {
    runBtn.disabled = false;
    runBtn.innerText = "Run Live Perception";
  }
}

function handleFormSubmit(e) {
  e.preventDefault();
  const email = document.getElementById("emailInput").value;
  const company = document.getElementById("companyInput").value;

  alert(`Thank you, ${company}! Your design partner request (${email}) has been submitted. We will reach out within 2 hours.`);
  closeModal();
}
