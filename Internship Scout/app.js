const STORAGE_KEY = "internship-scout-state-v3";
const FILTER_DEFAULTS = {
  text: "",
  source: "",
  status: "",
  location: "",
  company: "",
};

const seedJobs = [
  {
    id: "stripe-swe-2027",
    company: "Stripe",
    role: "Software Engineering Intern, Summer 2027",
    location: "United States",
    source: "Greenhouse",
    url: "https://stripe.com/jobs",
    tags: ["Backend", "Payments", "Early talent"],
    fit: 94,
  },
  {
    id: "figma-swe-2027",
    company: "Figma",
    role: "Software Engineer Intern, Summer 2027",
    location: "San Francisco, CA",
    source: "Lever",
    url: "https://www.figma.com/careers/",
    tags: ["Frontend", "Collaboration", "Design tools"],
    fit: 91,
  },
  {
    id: "datadog-swe-2027",
    company: "Datadog",
    role: "Software Engineering Intern, Summer 2027",
    location: "New York, NY",
    source: "Greenhouse",
    url: "https://www.datadoghq.com/careers/",
    tags: ["Infrastructure", "Observability", "Systems"],
    fit: 89,
  },
  {
    id: "microsoft-swe-2027",
    company: "Microsoft",
    role: "Explore Software Engineering Internship, Summer 2027",
    location: "Redmond, WA",
    source: "Workday",
    url: "https://careers.microsoft.com/",
    tags: ["Cloud", "Full stack", "University"],
    fit: 86,
  },
  {
    id: "notion-swe-2027",
    company: "Notion",
    role: "Software Engineer Intern, Product Engineering",
    location: "Remote",
    source: "Lever",
    url: "https://www.notion.so/careers",
    tags: ["Product", "TypeScript", "React"],
    fit: 88,
  },
  {
    id: "roblox-swe-2027",
    company: "Roblox",
    role: "Software Engineer Intern, Summer 2027",
    location: "San Mateo, CA",
    source: "Handshake",
    url: "https://careers.roblox.com/",
    tags: ["Platform", "C++", "Distributed systems"],
    fit: 84,
  },
];

const state = loadState();
const views = {
  discover: document.querySelector("#discover-view"),
  queue: document.querySelector("#queue-view"),
  sheet: document.querySelector("#sheet-view"),
  profile: document.querySelector("#profile-view"),
};

const titleByView = {
  discover: "Discover roles",
  queue: "Apply queue",
  sheet: "Spreadsheet registry",
  profile: "Candidate profile",
};

function loadState() {
  const fallback = {
    discovered: [],
    sheet: [],
    profile: {},
    selectedQueueIds: [],
    rejectedJobIds: [],
    filters: { ...FILTER_DEFAULTS },
  };

  try {
    return { ...fallback, ...JSON.parse(localStorage.getItem(STORAGE_KEY)) };
  } catch {
    return fallback;
  }
}

function persist() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  renderAll();
}

function setView(viewName) {
  Object.entries(views).forEach(([name, element]) => {
    element.classList.toggle("active", name === viewName);
  });
  document.querySelectorAll(".nav-tab").forEach((tab) => {
    tab.classList.toggle("active", tab.dataset.view === viewName);
  });
  document.querySelector("#view-title").textContent = titleByView[viewName];
}

function selectedSources() {
  return [...document.querySelectorAll('input[name="source"]:checked')].map((item) => item.value);
}

function scanSources() {
  const keywords = document.querySelector("#keywords").value.toLowerCase();
  const location = document.querySelector("#location").value;
  const sources = selectedSources();
  const status = document.querySelector("#scanStatus");

  status.textContent = "Scanning";

  window.setTimeout(() => {
    state.discovered = seedJobs
      .filter((job) => sources.includes(job.source))
      .filter((job) => {
        const locationMatch = location === "United States" || job.location === location || job.location === "Remote";
        const keywordMatch = ["software", "engineer", "intern", "2027"].some((word) => keywords.includes(word));
        return locationMatch && keywordMatch;
      })
      .map((job) => ({ ...job, seenAt: today() }));

    status.textContent = `${state.discovered.length} found`;
    persist();
  }, 650);
}

function normalizeScrapedJob(job, index) {
  return {
    id: job.job_id || `${job.site || "scraped"}-${index}-${job.url || Date.now()}`,
    company: job.company || "Unknown company",
    role: job.title || "Untitled role",
    location: job.location || "Unknown location",
    source: job.site || "Scraped",
    url: job.url || "#",
    tags: [job.posted_date, job.job_id].filter(Boolean),
    fit: "",
    description: job.description || "",
    seenAt: today(),
  };
}

async function loadScrapedJobs() {
  const status = document.querySelector("#scanStatus");
  status.textContent = "Loading jobs.json";

  try {
    const response = await fetch(`jobs.json?cache=${Date.now()}`);
    if (!response.ok) {
      throw new Error(`jobs.json returned ${response.status}`);
    }

    const scrapedJobs = await response.json();
    if (!Array.isArray(scrapedJobs) || scrapedJobs.length === 0) {
      state.discovered = [];
      state.sheet = [];
      state.selectedQueueIds = [];
      status.textContent = "jobs.json is empty";
      persist();
      return;
    }

    state.discovered = scrapedJobs.map(normalizeScrapedJob);
    state.sheet = state.sheet.filter((row) => state.discovered.some((job) => job.id === row.jobId));
    state.selectedQueueIds = [];
    status.textContent = `${state.discovered.length} scraped jobs`;
    persist();
  } catch (error) {
    status.textContent = "No jobs.json found";
    console.error(error);
  }
}

function today() {
  return new Date().toISOString().slice(0, 10);
}

function rowFromJob(job, status = "Discovered") {
  return {
    id: `${job.id}-${Date.now()}-${Math.random().toString(16).slice(2)}`,
    jobId: job.id,
    company: job.company,
    role: job.role,
    location: job.location,
    source: job.source,
    status,
    date: today(),
    url: job.url,
  };
}

function upsertJob(job, status) {
  const existing = state.sheet.find((row) => row.jobId === job.id);
  if (existing) {
    existing.status = status || existing.status;
    existing.date = today();
  } else {
    state.sheet.unshift(rowFromJob(job, status));
  }
}

function jobStatus(job) {
  if (state.rejectedJobIds.includes(job.id)) {
    return "Rejected";
  }
  const row = state.sheet.find((item) => item.jobId === job.id);
  if (row) {
    if (row.status === "Queued") return "Queued";
    if (row.status === "Applied") return "Applied";
    return "Approved";
  }
  return "Review";
}

function approveJob(job) {
  state.rejectedJobIds = state.rejectedJobIds.filter((id) => id !== job.id);
  upsertJob(job, "Approved");
  persist();
}

function rejectJob(job) {
  state.rejectedJobIds = [...new Set([...state.rejectedJobIds, job.id])];
  state.sheet = state.sheet.filter((row) => row.jobId !== job.id);
  state.selectedQueueIds = state.selectedQueueIds.filter((id) => state.sheet.some((row) => row.id === id));
  persist();
}

function restoreJob(job) {
  state.rejectedJobIds = state.rejectedJobIds.filter((id) => id !== job.id);
  persist();
}

function queueJob(job) {
  state.rejectedJobIds = state.rejectedJobIds.filter((id) => id !== job.id);
  upsertJob(job, "Queued");
  persist();
  setView("queue");
}

function normalized(value) {
  return String(value || "").toLowerCase();
}

function visibleJobs() {
  const filters = state.filters || FILTER_DEFAULTS;
  return state.discovered.filter((job) => {
    const status = jobStatus(job);
    if (!filters.status && status === "Rejected") return false;
    if (filters.status && filters.status !== status) return false;
    if (filters.source && job.source !== filters.source) return false;
    if (filters.location && !normalized(job.location).includes(normalized(filters.location))) return false;
    if (filters.company && !normalized(job.company).includes(normalized(filters.company))) return false;
    if (filters.text) {
      const haystack = normalized([job.role, job.company, job.location, job.source, ...(job.tags || [])].join(" "));
      if (!haystack.includes(normalized(filters.text))) return false;
    }
    return true;
  });
}

function renderJobs() {
  const list = document.querySelector("#jobResults");
  const template = document.querySelector("#jobCardTemplate");
  const jobs = visibleJobs();
  list.innerHTML = "";

  if (!state.discovered.length) {
    list.innerHTML = '<div class="empty-state">Load scraped jobs or run a demo scan to populate the review list.</div>';
    return;
  }

  if (!jobs.length) {
    list.innerHTML = '<div class="empty-state">No jobs match the current filters.</div>';
    return;
  }

  jobs.forEach((job) => {
    const card = template.content.firstElementChild.cloneNode(true);
    const status = jobStatus(job);
    card.querySelector("h4").textContent = job.role;
    card.querySelector(".source-badge").textContent = `${job.source} - ${status}`;
    card.classList.toggle("rejected", status === "Rejected");
    const fitText = job.fit ? ` - ${job.fit}% fit` : "";
    card.querySelector(".company-line").textContent = `${job.company} - ${job.location}${fitText}`;
    card.querySelector("a").href = job.url;
    card.querySelector(".add-btn").textContent = status === "Approved" ? "Approved" : "Approve";
    card.querySelector(".add-btn").disabled = status === "Approved";
    card.querySelector(".add-btn").addEventListener("click", () => {
      approveJob(job);
    });
    card.querySelector(".queue-btn").addEventListener("click", () => queueJob(job));

    const rejectButton = document.createElement("button");
    rejectButton.className = status === "Rejected" ? "button secondary" : "button danger";
    rejectButton.type = "button";
    rejectButton.textContent = status === "Rejected" ? "Restore" : "Reject";
    rejectButton.addEventListener("click", () => {
      if (status === "Rejected") {
        restoreJob(job);
      } else {
        rejectJob(job);
      }
    });
    card.querySelector(".job-actions").append(rejectButton);

    const tagRow = card.querySelector(".tag-row");
    (job.tags || []).forEach((tag) => {
      const tagElement = document.createElement("span");
      tagElement.className = "tag";
      tagElement.textContent = tag;
      tagRow.append(tagElement);
    });

    list.append(card);
  });
}

function renderSignals() {
  const signalList = document.querySelector("#signalList");
  const strongest = [...state.discovered]
    .sort((a, b) => Number(b.fit || 0) - Number(a.fit || 0))
    .slice(0, 4);

  signalList.innerHTML = strongest.length
    ? strongest
        .map(
          (job) =>
            `<div class="signal"><strong>${job.company}</strong><br>${(job.tags || ["Scraped posting"]).join(", ")}</div>`,
        )
        .join("")
    : '<div class="empty-state">Fit signals appear after discovery.</div>';
}

function renderMetrics() {
  const queued = state.sheet.filter((row) => row.status === "Queued");
  const applied = state.sheet.filter((row) => row.status === "Applied");
  const needsReview = state.discovered.filter((job) => jobStatus(job) === "Review");

  document.querySelector("#matchCount").textContent = visibleJobs().length;
  document.querySelector("#queueCount").textContent = queued.length;
  document.querySelector("#appliedCount").textContent = applied.length;
  document.querySelector("#reviewCount").textContent = needsReview.length;
}

function renderFilters() {
  const sourceSelect = document.querySelector("#filterSource");
  const currentSource = state.filters.source || "";
  const sources = [...new Set(state.discovered.map((job) => job.source).filter(Boolean))].sort();
  sourceSelect.innerHTML = '<option value="">All sources</option>';
  sources.forEach((source) => {
    const option = document.createElement("option");
    option.value = source;
    option.textContent = source;
    sourceSelect.append(option);
  });

  document.querySelector("#filterText").value = state.filters.text || "";
  sourceSelect.value = currentSource;
  document.querySelector("#filterStatus").value = state.filters.status || "";
  document.querySelector("#filterLocation").value = state.filters.location || "";
  document.querySelector("#filterCompany").value = state.filters.company || "";

  const rejected = state.rejectedJobIds.length;
  const approved = state.sheet.filter((row) => row.status === "Approved").length;
  document.querySelector("#filterSummary").textContent =
    `${visibleJobs().length} showing - ${state.discovered.length} scraped - ${approved} approved - ${rejected} rejected`;
}

function renderQueue() {
  const queue = state.sheet.filter((row) => row.status === "Queued");
  const container = document.querySelector("#queueList");
  container.innerHTML = "";

  if (!queue.length) {
    container.innerHTML = '<div class="empty-state">Queued applications will appear here.</div>';
    return;
  }

  queue.forEach((row) => {
    const item = document.createElement("article");
    item.className = "queue-item";
    item.innerHTML = `
      <input type="checkbox" value="${row.id}" ${state.selectedQueueIds.includes(row.id) ? "checked" : ""} aria-label="Select ${row.company}">
      <div>
        <strong>${row.company}</strong>
        <p>${row.role} - ${row.location}</p>
      </div>
      <a class="button primary" href="${row.url}" target="_blank" rel="noreferrer">Apply</a>
    `;

    item.querySelector("input").addEventListener("change", (event) => {
      if (event.target.checked) {
        state.selectedQueueIds.push(row.id);
      } else {
        state.selectedQueueIds = state.selectedQueueIds.filter((id) => id !== row.id);
      }
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    });

    container.append(item);
  });
}

function renderSheet() {
  const body = document.querySelector("#sheetBody");
  body.innerHTML = "";

  if (!state.sheet.length) {
    body.innerHTML = '<tr><td colspan="7" class="empty-state">No rows yet.</td></tr>';
    return;
  }

  state.sheet.forEach((row) => {
    const tr = document.createElement("tr");
    ["company", "role", "location", "source", "status", "date", "url"].forEach((key) => {
      const td = document.createElement("td");
      td.contentEditable = "true";
      td.textContent = row[key];
      td.addEventListener("blur", () => {
        row[key] = td.textContent.trim();
        localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
        renderMetrics();
      });
      tr.append(td);
    });
    body.append(tr);
  });
}

function renderProfile() {
  const form = document.querySelector("#profileForm");
  [...form.elements].forEach((element) => {
    if (element.name && state.profile[element.name] !== undefined) {
      element.value = state.profile[element.name];
    }
  });
}

function markSelectedApplied() {
  state.sheet.forEach((row) => {
    if (state.selectedQueueIds.includes(row.id)) {
      row.status = "Applied";
      row.date = today();
    }
  });
  state.selectedQueueIds = [];
  persist();
}

function addManualRow() {
  state.sheet.unshift({
    id: `manual-${Date.now()}`,
    jobId: "",
    company: "Company",
    role: "Software Engineering Intern, Summer 2027",
    location: "Location",
    source: "Manual",
    status: "Discovered",
    date: today(),
    url: "https://",
  });
  persist();
}

function exportCsv() {
  const headers = ["Company", "Role", "Location", "Source", "Status", "Date", "URL"];
  const rows = state.sheet.map((row) => [
    row.company,
    row.role,
    row.location,
    row.source,
    row.status,
    row.date,
    row.url,
  ]);
  const csv = [headers, ...rows]
    .map((cells) => cells.map((cell) => `"${String(cell).replaceAll('"', '""')}"`).join(","))
    .join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = `summer-2027-swe-internships-${today()}.csv`;
  link.click();
  URL.revokeObjectURL(link.href);
}

function saveProfile(event) {
  event.preventDefault();
  const formData = new FormData(event.currentTarget);
  state.profile = Object.fromEntries(formData.entries());
  persist();
}

function resetDemo() {
  localStorage.removeItem(STORAGE_KEY);
  state.discovered = [];
  state.sheet = [];
  state.profile = {};
  state.selectedQueueIds = [];
  state.rejectedJobIds = [];
  state.filters = { ...FILTER_DEFAULTS };
  renderAll();
}

function renderAll() {
  renderFilters();
  renderJobs();
  renderSignals();
  renderMetrics();
  renderQueue();
  renderSheet();
  renderProfile();
}

document.querySelectorAll(".nav-tab").forEach((button) => {
  button.addEventListener("click", () => setView(button.dataset.view));
});
document.querySelector("#scanBtn").addEventListener("click", scanSources);
document.querySelector("#loadScrapedBtn").addEventListener("click", loadScrapedJobs);
document.querySelector("#markAppliedBtn").addEventListener("click", markSelectedApplied);
document.querySelector("#addManualBtn").addEventListener("click", addManualRow);
document.querySelector("#exportCsvBtn").addEventListener("click", exportCsv);
document.querySelector("#profileForm").addEventListener("submit", saveProfile);
document.querySelector("#clearDemoBtn").addEventListener("click", resetDemo);
document.querySelector("#resetFiltersBtn").addEventListener("click", () => {
  state.filters = { ...FILTER_DEFAULTS };
  persist();
});
[
  ["#filterText", "text"],
  ["#filterSource", "source"],
  ["#filterStatus", "status"],
  ["#filterLocation", "location"],
  ["#filterCompany", "company"],
].forEach(([selector, key]) => {
  document.querySelector(selector).addEventListener("input", (event) => {
    state.filters[key] = event.target.value;
    persist();
  });
});

renderAll();
if (!state.discovered.length && !state.sheet.length) {
  loadScrapedJobs();
}
