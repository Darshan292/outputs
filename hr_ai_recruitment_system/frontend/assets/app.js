const state = { view: "dashboard", data: null };
const titles = {
  dashboard: ["Dashboard", "Enterprise hiring command center"],
  requisition: ["Requisition", "Client intake and AI job description generation"],
  intake: ["Resume Intake", "Upload ZIP, single, or multiple resume files"],
  candidates: ["Candidates", "Masked resume extraction and hybrid ranking"],
  pipeline: ["Pipeline", "Interview stages, comments, and scheduling"],
  architecture: ["AI Architecture", "Where the LLM, vector search, and controls live"]
};

async function api(path, options = {}) {
  const isFormData = options.body instanceof FormData;
  const response = await fetch(path, {
    ...options,
    headers: isFormData ? (options.headers || {}) : { "Content-Type": "application/json", ...(options.headers || {}) }
  });
  if (!response.ok) throw new Error((await response.json()).error || response.statusText);
  return response.json();
}

async function load() {
  state.data = await api("/api/state");
  render();
}

function setView(view) {
  state.view = view;
  render();
}

function render() {
  document.querySelectorAll("aside button[data-view]").forEach(button => {
    button.classList.toggle("active", button.dataset.view === state.view);
  });
  document.getElementById("title").textContent = titles[state.view][0];
  document.getElementById("subtitle").textContent = titles[state.view][1];
  const content = document.getElementById("content");
  if (!state.data) {
    content.innerHTML = `<div class="card">Loading...</div>`;
    return;
  }
  content.innerHTML = views[state.view]();
  bindDynamicEvents();
}

const views = {
  dashboard() {
    const candidates = state.data.candidates;
    const active = candidates.filter(c => c.stage !== "Resume Bank" && c.stage !== "Rejected");
    const avg = active.length ? Math.round(active.reduce((sum, c) => sum + c.score, 0) / active.length) : 0;
    const top = candidates.slice(0, 6);
    return `
      <section class="metrics">
        ${metric("Open Headcount", state.data.requirement.headcount)}
        ${metric("Parsed Resumes", candidates.length)}
        ${metric("Active Pipeline", active.length)}
        ${metric("Average Fit", avg)}
      </section>
      <section class="grid-2">
        <div class="card">
          <div class="panel-title"><h2>Top Ranked Candidates</h2><span class="pill blue">Hybrid AI</span></div>
          ${candidateTable(top)}
        </div>
        <div class="card">
          <div class="panel-title"><h2>Audit Log</h2><span class="pill green">Explainable</span></div>
          ${state.data.activities.map(a => `<p class="small"><strong>${a}</strong></p>`).join("")}
        </div>
      </section>`;
  },
  requisition() {
    return `
      <section class="grid-2">
        <div class="card">
          <div class="panel-title"><h2>Client Requirement</h2><button id="saveReq">Generate JD</button></div>
          <textarea id="reqText">${escapeHtml(state.data.requirement.raw_text)}</textarea>
        </div>
        <div class="card">
          <div class="panel-title"><h2>Career Portal JD</h2><span class="pill green">Generated</span></div>
          <div class="pre">${escapeHtml(state.data.job_description)}</div>
        </div>
      </section>`;
  },
  intake() {
    return `
      <section class="grid-2">
        <div class="card">
          <div class="panel-title"><h2>Add Resumes</h2><span class="pill blue">TXT PDF DOCX RTF ZIP</span></div>
          <form id="uploadForm" class="upload-box">
            <label>Resume files
              <input id="resumeFiles" name="resumes" type="file" multiple accept=".txt,.pdf,.docx,.rtf,.md,.zip" />
            </label>
            <div class="actions">
              <button type="submit" class="primary">Upload And Rank</button>
              <button type="button" id="ingestFromDisk">Re-ingest Resume Folder</button>
            </div>
            <p class="small" id="uploadStatus">Uploaded files are saved to the backend resume folder, then parsed, masked, extracted, vectorized, and ranked.</p>
          </form>
        </div>
        <div class="card">
          <div class="panel-title"><h2>Current Resume Files</h2><span class="pill green">${state.data.candidates.length} parsed</span></div>
          ${state.data.candidates.length ? `<table><thead><tr><th>Candidate</th><th>Source File</th><th></th></tr></thead><tbody>${state.data.candidates.map(c => `<tr>
            <td><strong>${escapeHtml(c.display_name)}</strong><div class="small">${c.stage} - score ${c.score}</div></td>
            <td>${escapeHtml(c.source_file)}</td>
            <td><a class="button-link" href="/api/candidates/${c.candidate_id}/resume" download>Download</a></td>
          </tr>`).join("")}</tbody></table>` : `<p class="small">No resumes parsed yet.</p>`}
        </div>
      </section>`;
  },
  candidates() {
    return `
      <section class="card">
        <div class="panel-title"><h2>Resume Intelligence</h2><span class="pill blue">${state.data.candidates.length} candidates</span></div>
        ${candidateTable(state.data.candidates)}
      </section>`;
  },
  pipeline() {
    const stages = ["Shortlisted", "Screening", "Technical", "Client Round", "Offer"];
    return `<section class="card"><div class="pipeline">${stages.map(stage => {
      const list = state.data.candidates.filter(c => c.stage === stage);
      return `<div class="stage"><h3>${stage} <span class="pill">${list.length}</span></h3>${list.map(card).join("") || `<p class="small">No candidates</p>`}</div>`;
    }).join("")}</div></section>`;
  },
  architecture() {
    return `
      <section class="grid-2">
        <div class="card">
          <h2>Backend AI Flow</h2>
          <div class="pre">Resume file -> parser adapter -> PII masker -> LLMExtractor -> structured profile -> TF-IDF vector index -> HybridCandidateRanker -> explainable score -> ATS workflow</div>
        </div>
        <div class="card">
          <h2>Why Not Only Vector Search?</h2>
          <p>Pure nearest-neighbor search can miss enterprise constraints. This system uses vector similarity for semantic fit, then combines it with hard controls: required skills, experience floor, budget cap, certification evidence, domain fit, and availability.</p>
          <p>LLM usage is isolated behind <code>backend/app/ai/llm.py</code>. With <code>OPENAI_API_KEY</code>, it calls a real LLM. Without a key, the deterministic local extractor keeps tests repeatable.</p>
        </div>
      </section>
      <section class="grid-3">
        ${quality("PII Before LLM", 100)}
        ${quality("Human Review Gate", 100)}
        ${quality("Explainability", 92)}
      </section>`;
  }
};

function candidateTable(candidates) {
  if (!candidates.length) return `<p class="small">No resumes ingested yet. Click Ingest Dummy Resumes.</p>`;
  return `<table><thead><tr><th>Candidate</th><th>Fit</th><th>Skills</th><th>Risks</th><th>Stage</th><th></th></tr></thead><tbody>
    ${candidates.map(c => `<tr>
      <td><strong>${escapeHtml(c.display_name)}</strong><div class="small">${c.source_file}<br>${c.extracted.total_experience} yrs - ${c.extracted.rate_lpa || "N/A"} LPA</div></td>
      <td><span class="${scoreClass(c.score)}">${c.score}</span><div class="small">${c.recommendation}</div></td>
      <td>${c.extracted.skills.slice(0, 7).map(s => `<span class="pill">${s}</span>`).join("")}</td>
      <td>${c.risks.length ? c.risks.map(r => `<span class="pill red">${escapeHtml(r)}</span>`).join("") : `<span class="pill green">No material risk</span>`}</td>
      <td><select data-stage="${c.candidate_id}">${["Resume Bank","Shortlisted","Screening","Technical","Client Round","Offer","Rejected"].map(s => `<option ${c.stage === s ? "selected" : ""}>${s}</option>`).join("")}</select></td>
      <td><div class="row-actions"><button data-open="${c.candidate_id}">Inspect</button><a class="button-link" href="/api/candidates/${c.candidate_id}/resume" download>Download</a></div></td>
    </tr>`).join("")}
  </tbody></table>`;
}

function card(c) {
  return `<div class="candidate-card">
    <strong>${escapeHtml(c.display_name)}</strong>
    <div class="small">${c.extracted.total_experience} yrs - ${c.extracted.domains.join(", ") || "Domain unknown"}</div>
    <span class="${scoreClass(c.score)}">${c.score}</span>
    <div><button data-open="${c.candidate_id}">Scorecard</button></div>
  </div>`;
}

function metric(label, value) {
  return `<div class="metric"><span>${label}</span><strong>${value}</strong></div>`;
}

function quality(label, value) {
  return `<div class="card"><h3>${label}</h3><strong>${value}%</strong><div class="bar"><span style="width:${value}%"></span></div></div>`;
}

function scoreClass(score) {
  if (score >= 75) return "score";
  if (score >= 55) return "score mid";
  return "score low";
}

function bindDynamicEvents() {
  document.querySelectorAll("[data-open]").forEach(button => button.onclick = () => openCandidate(button.dataset.open));
  document.querySelectorAll("[data-stage]").forEach(select => select.onchange = async () => {
    await api(`/api/candidates/${select.dataset.stage}/stage`, { method: "POST", body: JSON.stringify({ stage: select.value }) });
    await load();
  });
  const saveReq = document.getElementById("saveReq");
  if (saveReq) saveReq.onclick = async () => {
    state.data = { ...state.data, ...(await api("/api/requirements", { method: "POST", body: JSON.stringify({ raw_text: document.getElementById("reqText").value }) })) };
    await load();
  };
  const uploadForm = document.getElementById("uploadForm");
  if (uploadForm) uploadForm.onsubmit = uploadResumes;
  const ingestFromDisk = document.getElementById("ingestFromDisk");
  if (ingestFromDisk) ingestFromDisk.onclick = async () => {
    document.getElementById("uploadStatus").textContent = "Re-ingesting resume folder...";
    await api("/api/resumes/ingest", { method: "POST" });
    await load();
    state.view = "intake";
    render();
  };
}

async function uploadResumes(event) {
  event.preventDefault();
  const files = document.getElementById("resumeFiles").files;
  const status = document.getElementById("uploadStatus");
  if (!files.length) {
    status.textContent = "Choose at least one resume file or ZIP.";
    return;
  }
  const formData = new FormData();
  Array.from(files).forEach(file => formData.append("resumes", file));
  status.textContent = `Uploading ${files.length} file(s)...`;
  const result = await api("/api/resumes/upload", { method: "POST", body: formData });
  await load();
  state.view = "intake";
  render();
  const updatedStatus = document.getElementById("uploadStatus");
  if (updatedStatus) updatedStatus.textContent = `Uploaded and ranked ${result.saved_files.length} resume file(s).`;
}

async function openCandidate(id) {
  const { candidate } = await api(`/api/candidates/${id}`);
  document.getElementById("candidateTitle").textContent = candidate.display_name;
  document.getElementById("candidateSub").textContent = `${candidate.source_file} - ${candidate.stage}`;
  document.getElementById("candidateBody").innerHTML = `
    <section class="grid-2">
      <div class="card"><h3>AI Recommendation</h3><p>${escapeHtml(candidate.recommendation)}</p><p>${candidate.risks.length ? candidate.risks.map(escapeHtml).join("<br>") : "No material risk flagged."}</p></div>
      <div class="card"><h3>Score Breakdown</h3>${Object.entries(candidate.score_breakdown).map(([k,v]) => `<p class="small"><strong>${k}</strong>: ${v}</p>`).join("")}</div>
    </section>
    <section class="card"><h3>Masked Resume Sent To LLM</h3><div class="pre">${escapeHtml(candidate.masked_text)}</div></section>
    <section class="card">
      <div class="panel-title"><h3>Comments And Interview</h3><a class="button-link" href="/api/candidates/${candidate.candidate_id}/resume" download>Download Resume</a></div>
      <textarea id="commentText" placeholder="Add recruiter, panel, or client feedback"></textarea>
      <div class="actions"><button id="commentBtn">Save Comment</button><button id="scheduleBtn" class="primary">Prepare Interview</button></div>
      <div>${candidate.comments.map(c => `<p class="small"><strong>${escapeHtml(c.author)}</strong>: ${escapeHtml(c.text)}</p>`).join("") || `<p class="small">No comments yet.</p>`}</div>
    </section>`;
  document.getElementById("commentBtn").onclick = async () => {
    await api(`/api/candidates/${id}/comments`, { method: "POST", body: JSON.stringify({ author: "Recruiter", text: document.getElementById("commentText").value }) });
    await load();
    openCandidate(id);
  };
  document.getElementById("scheduleBtn").onclick = async () => {
    await api(`/api/candidates/${id}/schedule`, { method: "POST", body: JSON.stringify({ stage: candidate.stage, interviewer: "Workday Technical Panel" }) });
    await load();
    openCandidate(id);
  };
  document.getElementById("candidateDialog").showModal();
}

function escapeHtml(value) {
  return String(value || "").replace(/[&<>"']/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" }[ch]));
}

document.querySelectorAll("aside button[data-view]").forEach(button => button.onclick = () => setView(button.dataset.view));
document.getElementById("ingestBtn").onclick = async () => { await api("/api/resumes/ingest", { method: "POST" }); await load(); };
document.getElementById("rankBtn").onclick = async () => { await api("/api/match", { method: "POST" }); await load(); };
document.getElementById("closeDialog").onclick = () => document.getElementById("candidateDialog").close();

load();
