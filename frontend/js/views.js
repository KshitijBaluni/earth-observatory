function filters(opt) {
  return `<div class="bar"><select id="fc" aria-label="Region"><option value="">All regions</option>${Object.entries(
    R,
  )
    .map(([k, v]) => `<option value="${k}" ${F.c === k ? "selected" : ""}>${v[1]}</option>`)
    .join("")}</select>
<select id="fe" aria-label="Ecosystem"><option value="">All ecosystems</option>${["Forest", "River", "Wetland", "Agricultural", "Mangrove", "Peatland", "Savannah", "Grassland"].map((e) => `<option ${F.e === e ? "selected" : ""}>${e}</option>`).join("")}</select>
${
  opt
    ? `<select id="fs" aria-label="Status"><option value="">All statuses</option>${ST.map((e) => `<option ${F.s === e ? "selected" : ""}>${e}</option>`).join("")}</select>
<input type="date" id="d1" value="${F.d1}" aria-label="From"><input type="date" id="d2" value="${F.d2}" aria-label="To">`
    : ""
}
<input id="fq" placeholder="Search" value="${esc(F.q)}" aria-label="Search">${Object.values(F).some(Boolean) ? `<button class="btn" id="clr">Clear filters</button>` : ""}</div>`;
}
function bind(rows, name) {
  const cl = $("#clr");
  if (cl)
    cl.onclick = () => {
      F = { c: "", e: "", s: "", q: "", d1: "", d2: "" };
      render();
    };
  ["fc:c", "fe:e", "fs:s", "d1:d1", "d2:d2"].forEach((p) => {
    const [i, k] = p.split(":"),
      el = $("#" + i);
    if (el)
      el.onchange = () => {
        F[k] = el.value;
        render();
      };
  });
  const q = $("#fq");
  if (q)
    q.onkeydown = (e) => {
      if (e.key === "Enter") {
        F.q = q.value;
        render();
      }
    };
  q &&
    (q.onblur = () => {
      if (F.q !== q.value) {
        F.q = q.value;
        render();
      }
    });
  const x = $("#ex");
  if (x) x.onclick = () => csv(rows, name);
  document.querySelectorAll("tr[data-id],[data-id]").forEach((t) => {
    t.onclick = () => openD(t.dataset.id);
    /* preventDefault stops the same Enter from also pressing the panel's Close button once focus moves there. */
    t.onkeydown = (e) => {
      if (e.key === "Enter" || (e.key === " " && t.getAttribute("role") === "button")) {
        e.preventDefault();
        openD(t.dataset.id);
      }
    };
  });
}
function trend(a) {
  const m = {},
    n = !a.some((x) => x.ha != null);
  a.forEach((x) => {
    const k = x.date.slice(0, 7);
    m[k] = (m[k] || 0) + (n ? 1 : x.ha);
  });
  const ks = Object.keys(m).sort(),
    mx = Math.max(...ks.map((k) => m[k]), 1);
  return `<div class="bars">${ks.map((k) => `<div style="height:${(m[k] / mx) * 100}%"><i>${Math.round(m[k])}</i></div>`).join("")}</div><div style="display:flex;gap:6px;font-size:11px;color:var(--mu)">${ks.map((k) => `<span style="flex:1;text-align:center">${k.slice(5)}</span>`).join("")}</div>`;
}
/* Cells are escaped (live records carry text from external sources) unless the column is marked as markup (third item). Missing values show a dash. */
const cell = (c, r) => {
  const v = c[1](r);
  return v == null || v === "" ? "—" : c[2] ? v : esc(v);
};
/* The first cell (the record ID) is a real button, so keyboard and screen-reader users get a named control; the row stays clickable for mouse users. */
function table(cols, rows, tag) {
  return `<div class="tw"><table><tr>${cols.map((c) => `<th>${c[0]}</th>`).join("")}</tr>${rows.map((r) => `<tr data-id="${r.id}">${cols.map((c, i) => `<td>${i ? cell(c, r) : `<button type="button" class="rb">${cell(c, r)}<span class="sr">, open details</span></button>`}</td>`).join("")}</tr>`).join("") || `<tr><td colspan="9">No records match these filters. Clear a filter to see more.</td></tr>`}</table></div>`;
}
const stc = (r) => `<span class="bd ${sc(r.status)}"><i></i>${r.status}</span>`;
const exp = (n) => `<button class="btn" id="ex">Export CSV</button>`;
const views = [
  () => {
    const a = flt(AL),
      r = flt(RE),
      h = flt(HI),
      b = flt(BI),
      e = flt(EV),
      fv = e.filter((x) => x.status === "Field verified" || x.status === "Scientifically reviewed").length;
    return (
      filters(1) +
      `<div class="cards"><div class="card"><b>${a.length}</b><span>Change alerts</span></div><div class="card"><b>${HAN(a)}${a.some((x) => x.ha != null) ? " ha" : ""}</b><span>Flagged area (indicator)</span></div><div class="card"><b>${a.filter((x) => x.cat.startsWith("Forest")).length}</b><span>Forest-loss alerts</span></div><div class="card"><b>${a.filter((x) => /Wetland|Mangrove|Flood/.test(x.cat)).length}</b><span>Water ecosystem alerts</span></div><div class="card"><b>${r.length}</b><span>Restoration projects</span></div><div class="card"><b>${fv}</b><span>Verified/reviewed evidence</span></div><div class="card"><b>${a.filter((x) => x.status === "Unresolved").length}</b><span>Unresolved cases</span></div></div>
<div class="grid"><div class="pn"><h2>Map</h2>${mapSvg([...a, ...r, ...h, ...b], F.c)}</div><div><div class="pn"><h2>${a.some((x) => x.ha != null) ? "Flagged area by month (ha)" : "Alerts by month"}</h2>${trend(a)}</div><div class="pn"><h2>Evidence by status</h2>${donutBlock(e)}</div><div class="pn"><h2>Regional comparison</h2>${Object.entries(
        R,
      )
        .map(([k, v]) => {
          const n = a.filter((x) => x.rk === k).reduce((s, x) => s + x.ha, 0);
          return `<div style="margin:6px 0">${v[1]} <span style="color:var(--mu)">${Math.round(n)} ha</span><div class="pg"><i style="width:${Math.min(100, n / 4.1)}%"></i></div></div>`;
        })
        .join("")}</div></div></div>
<div class="pn"><h2>Latest alerts</h2>${table(
        [
          ["ID", (r) => r.id],
          ["Region", (r) => r.region],
          ["Type", (r) => r.type],
          ["Date", (r) => r.date],
          ["Status", stc, 1],
        ],
        a
          .slice()
          .sort((x, y) => y.date.localeCompare(x.date))
          .slice(0, 5),
      )}</div>`
    );
  },
  () => {
    const a = flt(AL);
    return (
      filters(1) +
      `<div class="pn"><div style="margin-bottom:12px">${mapSvg(a, F.c)}</div>${table(
        [
          ["ID", (r) => r.id],
          ["Region", (r) => r.region],
          ["Ecosystem", (r) => r.eco],
          ["Category", (r) => r.cat],
          ["Change", (r) => r.type],
          ["ha", (r) => r.ha],
          ["Conf.", (r) => `<span class="cf"><i style="width:${r.conf * 100}%"></i></span>${r.conf}`, 1],
          ["Source", (r) => r.src],
          ["Date", (r) => r.date],
          ["Status", stc, 1],
        ],
        a,
      )}</div>`
    );
  },
  () => {
    const r = flt(RE);
    return (
      filters(0) +
      `<div class="pn">${table(
        [
          ["ID", (r) => r.id],
          ["Project", (r) => r.name],
          ["Region", (r) => r.region],
          ["ha", (r) => r.ha],
          ["Start", (r) => r.start],
          ["Progress", (r) => `<div class="pg"><i style="width:${r.prog}%"></i></div>${r.prog}%`, 1],
          ["Field verification", (r) => r.field],
        ],
        r,
      )}</div>`
    );
  },
  () => {
    const h = flt(HI);
    return (
      filters(0) +
      `<div class="pn">${table(
        [
          ["ID", (r) => r.id],
          ["Project", (r) => r.name],
          ["Region", (r) => r.region],
          ["Approval ref", (r) => r.ref],
          ["Linked alerts", (r) => r.alerts.join(", ")],
          ["Obligation", (r) => r.oblig],
        ],
        h,
      )}</div>`
    );
  },
  () => {
    const b = flt(BI);
    return (
      filters(0) +
      `<div class="pn">${table(
        [
          ["ID", (r) => r.id],
          ["Species", (r) => r.species],
          ["IUCN (demo)", (r) => r.iucn],
          ["Basis", (r) => r.basis],
          ["Region", (r) => r.region],
          ["Date", (r) => r.date],
          ["Invasive", (r) => (r.invasive == null ? "Not reported" : r.invasive ? "Yes" : "No")],
        ],
        b,
      )}</div>`
    );
  },
  () => {
    const e = flt(EV);
    return (
      filters(1) +
      `<div class="pn">${table(
        [
          ["ID", (r) => r.id],
          ["Category", (r) => r.cat],
          ["Linked", (r) => r.link],
          ["Source", (r) => r.org],
          ["Observed", (r) => r.obs],
          ["Conf.", (r) => `<span class="cf"><i style="width:${r.conf * 100}%"></i></span>${r.conf}`, 1],
          ["Status", stc, 1],
        ],
        e,
      )}</div>`
    );
  },
  () => {
    const on = SRC.filter((s) => s[4] === "Connected").length;
    refreshSources();
    return `<div class="pn"><p style="color:var(--mu);margin-top:0">${API.ok ? `${on} of ${SRC.length} sources connected. Status updates each time you open this page.` : "No source is connected (no backend is running)."} Licence notes are starting points; verify each licence and API term before reuse. Keys are never included.</p><div class="tw"><table><tr><th>Source</th><th>Provides</th><th>Licence / access</th><th>State</th><th>Last run</th></tr>${SRC.map((s) => `<tr><td><a style="color:var(--bl)" href="${esc(s[1])}" target="_blank" rel="noopener">${esc(s[0])}</a></td><td>${esc(s[2])}</td><td style="white-space:normal;min-width:200px">${esc(s[3])}</td><td>${esc(s[4])}</td><td style="white-space:normal;min-width:170px">${lastRun(s)}</td></tr>`).join("")}</table></div></div>${attrPanel()}`;
  },
  () =>
    `<div class="pn"><p><b>Data status.</b> All records here are simulated demo data. Coordinates are jittered around real regional centres and are not real findings.</p><p><b>Indicators.</b> Each alert: definition (detected change in a named index), source, observation period, confidence (0–1, demo values), verification status, limitation (cloud cover, resolution, seasonality).</p><p><b>Statuses.</b> Detected → Corroborated → Field verified → Scientifically reviewed; Unresolved where evidence conflicts.</p><p><b>Not claimed.</b> Forest change is not automatically illegal deforestation. Overlap is not violation. Planted-tree counts are not restoration success. Vegetation indices are not biodiversity measures.</p></div>`,
  storyView,
  roadmapView,
  globeView,
];
/* GBIF datasets behind a source's records, most records first, each linked to its GBIF.org page (which gives
   the dataset's own citation). Named by title once the worker has looked it up, else by key. Collapsed by
   default: a live run can hold dozens. */
function attrDatasets(s) {
  const d = s.datasets || [],
    total = s.datasets_total || 0;
  if (!total) return "";
  const more =
    total > d.length ? `<li style="color:var(--mu)">Showing ${d.length} of ${total} datasets.</li>` : "";
  return `<details style="margin-top:6px"><summary style="cursor:pointer">Datasets cited (${total})</summary><ul style="margin:6px 0 0;padding-left:18px;overflow-wrap:anywhere">${d.map((x) => `<li><a style="color:var(--bl)" href="${esc(x.url)}" target="_blank" rel="noopener">${x.title ? esc(x.title) : `GBIF dataset ${esc(x.key)}`}</a> <span style="color:var(--mu)">(${x.records} record${x.records === 1 ? "" : "s"})</span></li>`).join("")}${more}</ul></details>`;
}
/* Attributions: one row per source that has records in the current mode (see refreshAttributions). */
function attrPanel() {
  refreshAttributions();
  const a = attrRows(),
    name = (s) => (s.source === "demo" ? "Illustrative demo dataset" : s.source);
  const body =
    a === null
      ? `<p style="color:var(--mu)">Loading…</p>`
      : a === false
        ? `<p>Attributions could not be loaded from the server. Try again by reopening this page.</p>`
        : a.length
          ? `<ul style="list-style:none;padding:0;margin:0">${a.map((s) => `<li style="padding:10px 0;border-top:1px solid var(--ln)"><b>${s.url ? `<a style="color:var(--bl)" href="${esc(s.url)}" target="_blank" rel="noopener">${esc(name(s))}</a>` : esc(name(s))}</b><br>${esc(s.credit || "—")}<br><span style="color:var(--mu)">Licence: ${s.licences.map((l) => `${esc(l.licence)} (${l.records} ${s.kind === "imagery" ? "image" : "record"}${l.records === 1 ? "" : "s"})`).join("; ")}</span>${attrDatasets(s)}</li>`).join("")}</ul>`
          : `<p>No records are held in this mode, so no data credit is needed.</p>`;
  return `<div class="pn"><h2>Attributions</h2><p style="color:var(--mu);margin-top:0">Credits for the records in ${mode === "live" ? "Connected" : "Demo"} mode${mode === "live" ? " and the satellite images cached for them, built from the licence stored on each record and image" : ", built from the licence stored on each record"}. Per-record credit, such as a GBIF rights holder, is shown in each record's panel. This is a summary: each provider's own terms apply.</p>${body}<p style="color:var(--mu);margin-bottom:0"><b>Software and fonts.</b> three.js r128 (MIT licence); Inter typeface (SIL Open Font Licence 1.1).</p></div>`;
}
/* A table that scrolls (sideways on narrow screens, or down past its max height) but holds nothing focusable gets
   a Tab stop and a name, so keyboard users can reach it and scroll it with the arrow keys. Tables with row buttons
   or links already scroll as focus moves through them. Re-checked after each render and on resize. */
function scrollRegions() {
  document.querySelectorAll("#app .tw").forEach((w) => {
    const s = w.scrollWidth > w.clientWidth + 1 || w.scrollHeight > w.clientHeight + 1;
    if (s && !w.querySelector("a[href],button,input,select,textarea,[tabindex]")) {
      const h = w.closest(".pn") && w.closest(".pn").querySelector("h2");
      w.tabIndex = 0;
      w.setAttribute("role", "region");
      w.setAttribute("aria-label", (h ? h.textContent : "Table") + " (scrollable table)");
    } else if (w.hasAttribute("tabindex")) {
      if (document.activeElement === w) return;
      w.removeAttribute("tabindex");
      w.removeAttribute("role");
      w.removeAttribute("aria-label");
    }
  });
}
addEventListener("resize", () => scrollRegions());
function render() {
  if (window._cl) {
    window._cl();
    window._cl = null;
  }
  const q = document.activeElement && document.activeElement.id;
  $("#nav").innerHTML = navHtml();
  $("#crumb").innerHTML = `Earth Observatory / ${GN[tab]} / <b>${META[tab][0]}</b>`;
  const pl = $("#pill");
  pl.textContent =
    mode === "live"
      ? LIVE.n
        ? "Live data · recent"
        : API.ok
          ? "Connected · no live data yet"
          : "Connected · not configured"
      : "Demo data · simulated";
  pl.className = "pill" + (mode === "live" ? " live" : "");
  pl.title =
    mode === "live" && LIVE.n ? `Alerts: last ${LIVE.days} days. Species records: last ${LIVE.sp} days.` : "";
  document.querySelectorAll("nav button").forEach(
    (b) =>
      (b.onclick = () => {
        tab = +b.dataset.t;
        F = { c: "", e: "", s: "", q: "", d1: "", d2: "" };
        $("#side").classList.remove("open");
        $("#scrim").classList.remove("on");
        render();
        scrollTo(0, 0);
      }),
  );
  const app = $("#app");
  if (mode === "live" && !LIVE.n) {
    app.innerHTML =
      `<div class="ph"><div><h1>${META[tab][0]}</h1></div></div><div class="pn">` +
      (API.ok
        ? `<h2>Connected data: no live records yet</h2><p>The backend is running, but no source has delivered records in the last ${LIVE.days || 7} days. Demo records are not substituted. Add a source key to the server-side .env and run the worker; see Data Sources.</p>`
        : `<h2>Connected data: not configured</h2><p>No live integrations are set up, so no records are shown. Demo records are not substituted. Add credentials server-side (e.g. FIRMS MAP_KEY, GFW API key, Copernicus account) and implement the connectors listed under Data Sources.</p>`) +
      `</div>`;
    return;
  }
  app.innerHTML = pageHead() + views[tab]();
  const rows = [flt(AL), null, flt(AL), flt(RE), flt(HI), flt(BI), flt(EV)][0];
  const m = [AL, AL, RE, HI, BI, EV][tab] || [];
  const data = [flt(AL), flt(AL), flt(RE), flt(HI), flt(BI), flt(EV), [], [], [], PLAN][tab] || [];
  bind(
    data,
    ["overview", "alerts", "restoration", "human_impact", "biodiversity", "evidence", "", "", "", "plan"][
      tab
    ] || "data",
  );
  const cn = $("#cnt");
  if (cn && tab <= 5) {
    cn.textContent =
      data.length +
      " record" +
      (data.length === 1 ? "" : "s") +
      (Object.values(F).some(Boolean) ? " match the current filters" : "");
  }
  if (q && $("#" + q) && q === "fq") $("#fq").focus();
  scrollRegions();
  if (tab === 8) initStory();
  if (tab === 10) initGlobe();
}
/* Closing the detail panel returns focus to the element that opened it. */
let dpFrom = null;
function closeD() {
  const dp = $("#dp");
  if (!dp.classList.contains("open")) return;
  dp.classList.remove("open");
  if (dp.contains(document.activeElement)) {
    const t = dpFrom && dpFrom.isConnected ? dpFrom : $("#app");
    t.focus();
  }
}
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") closeD();
});
function openD(id) {
  const x = ALL.find((o) => o.id === id);
  if (!x) return;
  const dp = $("#dp");
  if (!dp.contains(document.activeElement)) dpFrom = document.activeElement;
  const skip = ["kind", "rk", "ndvi"];
  let rel = ALL.filter(
    (o) =>
      o.id !== id &&
      (o.link === id ||
        x.link === o.id ||
        (x.alerts || []).includes(o.id) ||
        (o.alerts && o.alerts.includes(id))),
  );
  $("#dp").innerHTML =
    `<div class="dh"><div><div class="dk">${KIND[x.kind]}</div><h2 id="dp-h">${x.id}</h2></div><button class="btn" id="cl">Close</button></div><div class="db">${mode === "live" ? `<span class="tag">Live record · ${esc(x.source || "")}</span>` : `<span class="tag">Illustrative demo record</span>`}${x.status ? ` <span class="bd ${sc(x.status)}"><i></i>${x.status}</span>` : ""}<dl>${Object.entries(
      x,
    )
      .filter(([k, v]) => !skip.includes(k) && v != null)
      .map(
        ([k, v]) =>
          `<dt>${KL[k] || k.replace(/_/g, " ")}</dt><dd>${esc(Array.isArray(v) ? v.join(", ") : v)}</dd>`,
      )
      .join(
        "",
      )}</dl>${x.kind === "restoration" ? `<h3>Vegetation index trend (demo)</h3><div class="bars" style="height:70px">${[0.6, 0.75, 0.9, 1].map((m, i) => `<div style="height:${x.ndvi * m * 200}%"><i>${(x.ndvi * m).toFixed(2)}</i></div>`).join("")}</div>` : ""}${x.kind === "alert" ? (liveImg(x) ? `<p style="color:var(--mu)">This is an indicator; verification may be needed.</p><section id="dp-img" aria-labelledby="dp-img-h"></section>` : `<p style="color:var(--mu)">Historical comparison: baseline period not loaded in demo. This is an indicator; verification may be needed.</p>`) : ""}${rel.length ? `<h3>Linked records</h3>${rel.map((o) => `<div><a href="#" data-l="${o.id}" style="color:var(--bl)">${o.id}</a> ${esc(o.cat || o.name || o.type || "")}</div>`).join("")}` : ""}</div>`;
  $("#dp").classList.add("open");
  if (liveImg(x)) loadImagery(x.id);
  $("#cl").focus();
  $("#cl").onclick = closeD;
  document.querySelectorAll("[data-l]").forEach(
    (a) =>
      (a.onclick = (e) => {
        e.preventDefault();
        openD(a.dataset.l);
      }),
  );
}
/* Sentinel-2 thumbnails for live alerts (issue #12), from /api/v1/imagery/{id}.
   Demo alerts never show real imagery: a real image next to a simulated alert would suggest it was observed.
   Each PNG is rendered on the server's first request and counts against its daily cap, so only true colour
   loads with the panel; NDVI waits for a click. If the API has no imagery route or no CDSE client, the
   section says so and nothing else changes. */
const liveImg = (x) => x.kind === "alert" && mode === "live" && API.ok;
const IMG_KIND = { truecolor: "True colour", ndvi: "Vegetation index (NDVI)" };
function imgFig(im) {
  const s = im.scene,
    when = s && s.captured_at ? s.captured_at.slice(0, 10) : null,
    cap =
      (im.period === "before" ? "Before" : "After") +
      (when ? ` · scene ${when}` : ` · ${im.window.from} to ${im.window.to}`) +
      (s && s.cloud_pct != null ? ` · ${Math.round(s.cloud_pct)} % cloud` : "");
  return `<figure><img src="${esc(im.url.replace(/^\//, ""))}" alt="${esc(IMG_KIND[im.kind] + ", " + cap)}" width="512" height="512" loading="lazy" decoding="async"><figcaption>${esc(cap)}</figcaption></figure>`;
}
function imgRow(d, kind) {
  const ims = d.images.filter((im) => im.kind === kind);
  return `<h4>${IMG_KIND[kind]}</h4><div class="imgs">${ims.map(imgFig).join("")}</div>`;
}
async function loadImagery(id) {
  const d = await getJSON("api/v1/imagery/" + encodeURIComponent(id), 5000),
    box = $("#dp-img");
  if (!box || $("#dp-h").textContent !== id) return; /* the panel moved on to another record */
  const h = `<h3 id="dp-img-h">Satellite imagery</h3>`;
  if (!d || !d.configured || !Array.isArray(d.images)) {
    box.innerHTML = `${h}<p class="imn">${d ? "Satellite imagery is not configured on this server." : "No satellite imagery available for this alert."}</p>`;
    return;
  }
  const hasNdvi = d.images.some((im) => im.kind === "ndvi");
  box.innerHTML = `${h}<p class="imn">${esc(d.note || "")}</p>${imgRow(d, "truecolor")}<div id="dp-ndvi">${hasNdvi ? `<button class="btn" id="dp-ndvi-b">Show vegetation index (NDVI)</button>` : ""}</div><p class="imn">${esc(d.attribution || "")}${d.licence ? " · " + esc(d.licence) : ""}</p>`;
  const wire = () =>
    box.querySelectorAll("img").forEach((img) => {
      if (img.dataset.w) return;
      img.dataset.w = 1;
      img.onerror = () => {
        img.replaceWith(
          Object.assign(document.createElement("div"), { className: "imx", textContent: "No image" }),
        );
      };
    });
  wire();
  const b = $("#dp-ndvi-b");
  if (b)
    b.onclick = () => {
      $("#dp-ndvi").innerHTML = imgRow(d, "ndvi");
      wire();
      const h4 = $("#dp-ndvi h4");
      if (h4) {
        h4.tabIndex = -1;
        h4.focus();
      }
    };
}
