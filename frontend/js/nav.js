const ICO = {
  10: '<circle cx="8" cy="8" r="6"/><path d="M2 8h12M8 2c2.5 2 2.5 10 0 12M8 2c-2.5 2-2.5 10 0 12"/>',
  8: '<circle cx="8" cy="8" r="6"/><path d="M6.5 5.5l4 2.5-4 2.5z"/>',
  0: '<rect x="2" y="2" width="5" height="5" rx="1"/><rect x="9" y="2" width="5" height="5" rx="1"/><rect x="2" y="9" width="5" height="5" rx="1"/><rect x="9" y="9" width="5" height="5" rx="1"/>',
  1: '<circle cx="8" cy="8" r="6"/><circle cx="8" cy="8" r="2.5"/><path d="M8 8l4-3"/>',
  2: '<path d="M3 13c0-6 4-9 10-9 0 6-3 10-9 10"/><path d="M3 13l6-6"/>',
  3: '<path d="M3 14V4h6v10M9 8h4v6M5 7h2M5 10h2M2 14h12"/>',
  4: '<path d="M1.5 8S4 3.5 8 3.5 14.5 8 14.5 8 12 12.5 8 12.5 1.5 8 1.5 8z"/><circle cx="8" cy="8" r="2"/>',
  5: '<path d="M8 1.5l5 2v4c0 3-2 5.5-5 7-3-1.5-5-4-5-7v-4z"/><path d="M5.8 8l1.7 1.7 3-3"/>',
  6: '<ellipse cx="8" cy="4" rx="5" ry="2"/><path d="M3 4v8c0 1.1 2.2 2 5 2s5-.9 5-2V4M3 8c0 1.1 2.2 2 5 2s5-.9 5-2"/>',
  7: '<path d="M3.5 2h6l3 3v9h-9z"/><path d="M9.5 2v3h3M5.5 8h5M5.5 11h5"/>',
  9: '<path d="M2 4h6M5 8h8M3 12h7"/>',
};
const GR = [
    ["Briefing", [8, 10]],
    ["Observe", [0, 1, 2, 3, 4]],
    ["Evidence", [5]],
    ["Planning", [9]],
    ["Reference", [6, 7]],
  ],
  GN = [
    "Observe",
    "Observe",
    "Observe",
    "Observe",
    "Observe",
    "Evidence",
    "Reference",
    "Reference",
    "Briefing",
    "Planning",
    "Briefing",
  ];
const META = [
  ["Global overview", "Condition, change and verification status across the five pilot regions."],
  [
    "Earth Monitor",
    "Satellite detections are indicators, not proof of illegal activity or ecological damage.",
  ],
  [
    "Restoration intelligence",
    "Progress is not success: outcomes need vegetation structure and field evidence, not planted-tree counts.",
  ],
  ["Human impact", "A spatial overlap is not proof of a legal violation."],
  [
    "Biodiversity",
    "Observed, predicted, modelled and field-verified records are kept distinct. Vegetation indices do not measure biodiversity.",
  ],
  [
    "Evidence registry",
    "Project \u2192 location \u2192 satellite observation \u2192 impact \u2192 obligation \u2192 field observation \u2192 verified outcome.",
  ],
  ["Data sources", "Candidate public datasets with access and licence conditions."],
  ["Methodology and limitations", "How indicators are defined, and what they can and cannot show."],
  ["Story", "A guided tour of the pilot regions."],
  [
    "Planning and phases",
    "POC build status, the path to a production v1 and open decisions. Durations are indicative, not commitments.",
  ],
  [
    "3D Globe",
    "Rotate the Earth, then zoom into a pilot region for a 3D terrain view with alerts, restoration, human-impact and biodiversity markers. Terrain relief is procedural, not real elevation. Records are demo data.",
  ],
];
const KIND = {
  alert: "Environmental alert",
  restoration: "Restoration project",
  human: "Human-impact project",
  bio: "Biodiversity record",
  evidence: "Evidence record",
};
const KL = {
  licence: "Licence",
  id: "ID",
  src: "Detection source",
  ha: "Area (ha)",
  conf: "Confidence",
  lat: "Latitude",
  lon: "Longitude",
  eco: "Ecosystem",
  cat: "Category",
  type: "Change type",
  obs: "Observed",
  proc: "Processed",
  org: "Source organisation",
  url: "Source URL",
  method: "Methodology",
  ver: "Version",
  link: "Linked alert",
  prog: "Progress (%)",
  field: "Field verification",
  start: "Start date",
  obj: "Objective",
  ref: "Approval reference",
  oblig: "Obligation",
  open: "Open question",
  iucn: "IUCN status (demo)",
  basis: "Record basis",
  date: "Date",
  status: "Status",
  region: "Region",
  country: "Country",
  name: "Name",
  species: "Species",
  invasive: "Invasive",
  alerts: "Linked alerts",
  reviewer: "Reviewer",
  notes: "Notes",
  source: "Dataset",
};
function navHtml() {
  return GR.map(
    ([g, ids]) =>
      `<div class="ng">${g}</div>` +
      ids
        .map(
          (i) =>
            `<button class="${i === tab ? "on" : ""}" data-t="${i}" ${i === tab ? 'aria-current="page"' : ""}><svg viewBox="0 0 16 16" aria-hidden="true">${ICO[i]}</svg>${TABS[i]}</button>`,
        )
        .join(""),
  ).join("");
}
function pageHead() {
  if (tab === 8) return `<h1 class="sr">${META[8][0]}</h1>`;
  const m = META[tab];
  return `<div class="ph"><div><h1>${m[0]}</h1><p>${mode === "live" ? m[1].replace("Records are demo data.", "Records are live detections: indicators, not proof.") : m[1]}</p><div class="meta" id="cnt"></div></div>${tab <= 5 || tab === 9 ? `<button class="btn pri" id="ex">Export CSV</button>` : ""}</div>`;
}
function setup() {
  const side = $("#side"),
    sc2 = $("#scrim"),
    gs = $("#gs"),
    gr = $("#gr");
  const menu = $("#menu"),
    closeSide = () => {
      if (!side.classList.contains("open")) return;
      side.classList.remove("open");
      sc2.classList.remove("on");
      menu.setAttribute("aria-expanded", "false");
      if (side.contains(document.activeElement)) menu.focus();
    };
  menu.onclick = () => {
    side.classList.add("open");
    sc2.classList.add("on");
    menu.setAttribute("aria-expanded", "true");
    const b = side.querySelector("nav .on") || side.querySelector("nav button");
    if (b) b.focus();
  };
  sc2.onclick = closeSide;
  $("#theme").onclick = () => {
    const d = getComputedStyle(document.documentElement).getPropertyValue("--bg").trim() === "#0e1621";
    document.documentElement.dataset.theme = d ? "light" : "dark";
  };
  /* Combobox pattern: focus stays in the input, the arrow keys move aria-activedescendant through the options,
     Enter opens the chosen record, and the result count is announced through the #gs-st status region. */
  const st = $("#gs-st"),
    opts = () => [...gr.querySelectorAll('[role="option"]')],
    pick = (i) => {
      const o = opts();
      o.forEach((x, j) => x.setAttribute("aria-selected", j === i ? "true" : "false"));
      if (o[i]) {
        gs.setAttribute("aria-activedescendant", o[i].id);
        o[i].scrollIntoView({ block: "nearest" });
      } else gs.removeAttribute("aria-activedescendant");
    },
    hideGr = () => {
      gr.classList.remove("on");
      gs.setAttribute("aria-expanded", "false");
      gs.removeAttribute("aria-activedescendant");
    };
  gs.oninput = () => {
    const q = gs.value.trim().toLowerCase();
    if (q.length < 2) {
      hideGr();
      st.textContent = "";
      return;
    }
    const all = ALL.filter((x) => JSON.stringify(x).toLowerCase().includes(q)),
      m = all.slice(0, 8);
    gr.innerHTML =
      m
        .map(
          (x, i) =>
            `<button type="button" role="option" tabindex="-1" aria-selected="false" id="gr-${i}" data-o="${x.id}"><b>${x.id}</b><span>${esc(x.cat || x.name || x.species || x.type || "")} \u00b7 ${esc(x.region || "")}</span></button>`,
        )
        .join("") || `<div class="em">No records match \u201c${esc(q)}\u201d</div>`;
    /* An empty list is not a listbox: the "no records" message is plain text and is announced via the status. */
    if (m.length) gr.setAttribute("role", "listbox");
    else gr.removeAttribute("role");
    gr.classList.add("on");
    gs.setAttribute("aria-expanded", m.length ? "true" : "false");
    gs.removeAttribute("aria-activedescendant");
    st.textContent = m.length
      ? `${all.length} record${all.length === 1 ? "" : "s"} found${all.length > m.length ? `, first ${m.length} shown` : ""}. Use the up and down arrow keys to choose.`
      : "No records match.";
  };
  gs.onkeydown = (e) => {
    const o = opts();
    if (!gr.classList.contains("on") || !o.length) return;
    const i = o.findIndex((x) => x.getAttribute("aria-selected") === "true");
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      pick(e.key === "ArrowDown" ? (i + 1) % o.length : i <= 0 ? o.length - 1 : i - 1);
    } else if (e.key === "Enter" && i >= 0) {
      e.preventDefault();
      o[i].click();
    }
  };
  gr.onclick = (e) => {
    const b = e.target.closest("[data-o]");
    if (b) {
      hideGr();
      gs.value = "";
      st.textContent = "";
      openD(b.dataset.o);
    }
  };
  document.addEventListener("keydown", (e) => {
    if (e.key === "/" && !/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) {
      e.preventDefault();
      gs.focus();
    }
    if (e.key === "Escape") {
      hideGr();
      closeSide();
    }
  });
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".gs")) hideGr();
  });
}
