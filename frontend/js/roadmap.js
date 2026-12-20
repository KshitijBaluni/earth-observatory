const POC = [
  [
    "Phase 1",
    "Product foundation",
    "Navigation, data model, global dashboard, demo/connected switch",
    "Done",
  ],
  [
    "Phase 2",
    "Geospatial intelligence",
    "Real boundaries, region zoom, story map, filters. No tiles or imagery yet",
    "Done",
  ],
  [
    "Phase 3",
    "Restoration and human impact",
    "Project tracking with linked alerts and obligations (demo records)",
    "Done",
  ],
  [
    "Phase 4",
    "Evidence and data",
    "Evidence registry, source register, CSV export. No live connectors",
    "Done",
  ],
  [
    "Phase 5",
    "Validation",
    "Automated desktop and mobile browser checks, data-relationship checks, fixes",
    "Done",
  ],
];
const PP = [
  {
    k: "P0",
    n: "Foundations and licensing",
    s: 1,
    e: 3,
    goal: "Settle what data can legally and scientifically be used before building on it.",
    del: [
      "Licence review for GFW, IUCN, GBIF, Copernicus and national sources",
      "Indicator catalogue: definition, method, limitation per indicator",
      "Pilot partner shortlist for Uttarakhand field verification",
      "Disclaimer and methodology reviewed by a domain expert",
    ],
    exit: "Signed-off data-source register with commercial-use position for every source.",
  },
  {
    k: "P1",
    n: "Platform core",
    s: 3,
    e: 9,
    goal: "Replace the single-file prototype with the modular monolith.",
    del: [
      "FastAPI service and PostGIS schema migrated from the demo data model",
      "Next.js and MapLibre front end on the same data model",
      "Authentication, roles (public, analyst, reviewer) and audit log",
      "Docker Compose, CI pipeline, environment-based configuration",
    ],
    exit: "Demo records served from the API with the current UI behaviour intact.",
  },
  {
    k: "P2",
    n: "Live data connectors",
    s: 8,
    e: 14,
    goal: "Bring in real data with provenance, one source at a time.",
    del: [
      "NASA FIRMS and GBIF connectors first (documented APIs)",
      "Global Forest Watch and Copernicus (Sentinel-2) after licence sign-off",
      "Store source URL, retrieval time and raw payload with every record",
      "Data-quality checks and visible missing-data reporting",
    ],
    exit: "At least three live sources shown in Connected mode, each labelled with source and timestamp.",
  },
  {
    k: "P3",
    n: "Geospatial analytics",
    s: 12,
    e: 18,
    goal: "Produce change indicators the platform can defend.",
    del: [
      "Change-detection pipelines with uncertainty estimates",
      "Cloud Optimized GeoTIFF handling and vector tiles",
      "Sub-national boundaries (Uttarakhand, Dutch provinces) with licences checked",
      "Historical baseline comparison on every alert",
    ],
    exit: "Validated indicators on the Uttarakhand pilot with documented accuracy limits.",
  },
  {
    k: "P4",
    n: "Evidence and review workflow",
    s: 16,
    e: 22,
    goal: "Turn the registry into a traceable, reviewable record.",
    del: [
      "Evidence version history and status transitions with reviewer sign-off",
      "Field-observation import (for example ODK or KoBo exports)",
      "Links from project to alert to obligation to verified outcome",
      "Scientific review process with named reviewers",
    ],
    exit: "One complete chain from project to verified outcome, reviewed by an external expert.",
  },
  {
    k: "P5",
    n: "Pilot hardening and launch",
    s: 22,
    e: 28,
    goal: "Make the Uttarakhand pilot safe to put in front of users.",
    del: [
      "Security review and performance testing",
      "Accessibility audit (WCAG 2.1 AA)",
      "Methodology and data-quality pages published",
      "Monitoring, backups and an incident process",
    ],
    exit: "Pilot launched to invited partners with a feedback channel.",
  },
];
const DEC = [
  [
    "Data licences",
    "Which sources allow commercial reuse, and under what attribution terms?",
    "Needed before P2",
  ],
  [
    "Sub-national boundaries",
    "Which authoritative source supplies Uttarakhand and Dutch province boundaries?",
    "Needed before P3",
  ],
  [
    "Verification authority",
    "Who reviews evidence and signs off \u201cfield verified\u201d and \u201cscientifically reviewed\u201d?",
    "Needed before P4",
  ],
  [
    "Hosting and data residency",
    "EU hosting, and what personal or sensitive field data will be stored?",
    "Needed before P1",
  ],
  ["Map tiles", "Self-hosted tiles or a commercial provider, given licence and cost?", "Needed before P1"],
  [
    "Public vs commercial split",
    "Which features belong to the public observatory and which to the commercial platform?",
    "Needed before launch",
  ],
];
const WK = 28;
const PLAN = [
  ...POC.map((p) => ({ id: p[0], track: "POC build", item: p[1], detail: p[2], weeks: "", status: p[3] })),
  ...PP.map((p) => ({
    id: p.k,
    track: "Production v1",
    item: p.n,
    detail: p.goal,
    weeks: p.s + "-" + p.e,
    status: "Planned (indicative)",
  })),
  ...DEC.map((d, i) => ({
    id: "D" + (i + 1),
    track: "Open decision",
    item: d[0],
    detail: d[1],
    weeks: "",
    status: d[2],
  })),
];
function roadmapView() {
  const done = POC.filter((p) => p[3] === "Done").length;
  const gantt = PP.map(
    (p) =>
      `<div class="gn"><span><b>${p.k}</b> ${p.n}</span><div class="gt" role="img" aria-label="Weeks ${p.s} to ${p.e}"><i style="left:${((p.s - 1) / WK) * 100}%;width:${((p.e - p.s + 1) / WK) * 100}%"></i></div><em>Wk ${p.s}\u2013${p.e}</em></div>`,
  ).join("");
  const det = PP.map(
    (p, i) =>
      `<details class="ph2" ${i === 0 ? "open" : ""}><summary><span class="bd s2"><i></i>Planned</span> <b>${p.k}</b> ${p.n} <em>Weeks ${p.s}\u2013${p.e}</em></summary><div class="pb"><p>${p.goal}</p><h3>Deliverables</h3><ul>${p.del.map((d) => `<li>${d}</li>`).join("")}</ul><p><b>Exit criteria:</b> ${p.exit}</p></div></details>`,
  ).join("");
  return `<div class="cards"><div class="card"><b>${done}/${POC.length}</b><span>POC phases complete</span></div><div class="card"><b>${PP.length}</b><span>Production phases planned</span></div><div class="card"><b>${WK}</b><span>Indicative weeks to pilot</span></div><div class="card"><b>${DEC.length}</b><span>Open decisions</span></div></div>
<div class="pn"><h2>Path to production v1 (indicative timeline)</h2><p style="color:var(--mu);margin:0 0 8px;font-size:13px">Planning assumptions for discussion. They are not commitments or estimates validated with a delivery team.</p>${gantt}</div>
<div class="pn"><h2>Phase details</h2>${det}</div>
<div class="grid eq"><div class="pn"><h2>This prototype: POC build phases</h2><div class="tw"><table><tr><th>Phase</th><th>Scope</th><th>Status</th></tr>${POC.map((p) => `<tr><td>${p[0]}</td><td style="white-space:normal"><b>${p[1]}</b><br><span style="color:var(--mu)">${p[2]}</span></td><td><span class="bd s3"><i></i>${p[3]}</span></td></tr>`).join("")}</table></div></div>
<div class="pn"><h2>What is real, simulated or not built</h2><div class="tw"><table><tr><th>Item</th><th>State</th></tr><tr><td>Country and regional boundaries</td><td><span class="bd s3"><i></i>Real (Natural Earth)</span></td></tr><tr><td>Region centre coordinates</td><td><span class="bd s3"><i></i>Real</span></td></tr><tr><td>Demo mode and this public site</td><td><span class="bd s1"><i></i>Simulated demo</span></td></tr><tr><td>Projects, obligations, evidence</td><td><span class="bd s1"><i></i>Demo only, no live source</span></td></tr><tr><td>Backend and database</td><td><span class="bd s3"><i></i>Built, not hosted yet</span></td></tr><tr><td>Fire and species feeds (FIRMS, GBIF)</td><td><span class="bd s3"><i></i>Built, Connected mode</span></td></tr><tr><td>Sentinel-2 images of live alerts</td><td><span class="bd s3"><i></i>Built, Connected mode</span></td></tr><tr><td>Map tiles</td><td><span class="bd s5"><i></i>Not built</span></td></tr><tr><td>User accounts</td><td><span class="bd s5"><i></i>Not built</span></td></tr></table></div></div></div>
<div class="pn"><h2>Open decisions</h2><div class="tw"><table><tr><th>Topic</th><th>Question</th><th>Timing</th></tr>${DEC.map((d) => `<tr><td><b>${d[0]}</b></td><td style="white-space:normal">${d[1]}</td><td>${d[2]}</td></tr>`).join("")}</table></div></div>`;
}
