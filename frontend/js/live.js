$("#m-demo").onclick = () => setMode("demo");
$("#m-live").onclick = () => setMode("live");
/* Data loading. When served by the backend, demo records come from the API (SQLite).
   Without a backend (e.g. GitHub Pages) the inline demo data above is used unchanged.
   Connected mode loads live records separately; demo and live are never mixed. */
const API = { ok: false },
  LIVE = { n: 0, days: 0, d: null },
  DEMO = {};
const SETS = [
  ["alerts", AL],
  ["restoration", RE],
  ["human_activity", HI],
  ["biodiversity", BI],
  ["evidence", EV],
];
const put = (a, b) => a.splice(0, a.length, ...b);
function useData(d) {
  SETS.forEach(([k, a]) => put(a, d[k] || []));
  put(ALL, [...AL, ...RE, ...HI, ...BI, ...EV]);
}
function useSources(d) {
  if (d && d.sources)
    put(
      SRC,
      d.sources.map((s) => [
        s.name,
        s.url,
        s.provides,
        s.terms,
        s.state,
        s.last_run,
        s.configured,
        s.interval_minutes,
      ]),
    );
}
/* Data Sources view: last run per source, from /api/v1/sources (fields 5-7 of each SRC row). */
const ago = (iso) => {
  const m = Math.round((Date.now() - new Date(iso)) / 6e4);
  return m < 1
    ? "just now"
    : m < 60
      ? m + " min ago"
      : m < 2880
        ? Math.round(m / 60) + " h ago"
        : Math.round(m / 1440) + " days ago";
};
const every = (m) =>
  m ? (m % 1440 ? "every " + m / 60 + " h" : m === 1440 ? "daily" : "every " + m / 1440 + " days") : "";
function lastRun(s) {
  const r = s[5],
    cfg = s[6],
    iv = every(s[7]);
  if (cfg === false) return '<span style="color:var(--am)">Key missing on server</span>';
  if (!r) return cfg ? `Not run yet${iv ? " · " + iv : ""}` : "—";
  if (!r.finished_at) return `Running since ${ago(r.started_at)}`;
  if (r.error)
    return `<span style="color:var(--rd)">Failed ${ago(r.started_at)}</span><br><small style="color:var(--mu)">${esc(r.error.slice(0, 160))}</small>`;
  return `<span style="color:var(--gr)">OK</span> ${ago(r.finished_at)} · ${r.rows_added} rows${iv ? '<br><small style="color:var(--mu)">' + iv + "</small>" : ""}`;
}
/* Data Sources view, Attributions panel: credits for the records held in the current mode, from
   /api/v1/attributions (built from the licence stored on each row). Without a backend only the inline
   demo data is shown, so it credits that alone. */
const DEMO_CREDIT = "Earth Observatory illustrative demo dataset. Simulated records, no third-party data.",
  ATTR = { demo: null, live: null, at: { demo: 0, live: 0 } };
function attrRows() {
  const a = ATTR[mode];
  if (a) return a.sources || false;
  if (API.ok) return null;
  return mode === "demo"
    ? [
        {
          source: "demo",
          credit: DEMO_CREDIT,
          records: ALL.length,
          licences: [{ licence: "Illustrative demo data (not real observations)", records: ALL.length }],
        },
      ]
    : [];
}
async function refreshAttributions() {
  const m = mode;
  if (!API.ok || Date.now() - ATTR.at[m] < 15e3) return;
  ATTR.at[m] = Date.now();
  const d = await getJSON("api/v1/attributions?mode=" + m, 5000);
  ATTR[m] = d || { sources: false };
  if (tab === 6 && mode === m) render();
}
let srcAt = 0;
async function refreshSources() {
  if (!API.ok || Date.now() - srcAt < 15e3) return;
  srcAt = Date.now();
  const d = await getJSON("api/v1/sources", 5000);
  if (d) {
    useSources({ sources: d });
    if (tab === 6) render();
  }
}
async function getJSON(u, ms) {
  const c = new AbortController(),
    t = setTimeout(() => c.abort(), ms);
  try {
    const r = await fetch(u, { signal: c.signal });
    return r.ok ? await r.json() : null;
  } catch (e) {
    return null;
  } finally {
    clearTimeout(t);
  }
}
async function boot() {
  const d = await getJSON("api/v1/bootstrap?mode=demo", 1500);
  if (d) {
    useData(d);
    useSources(d);
    API.ok = true;
  }
  SETS.forEach(([k, a]) => (DEMO[k] = [...a]));
  setup();
  render();
}
async function setMode(m) {
  mode = m;
  $("#m-demo").className = m === "demo" ? "on" : "";
  $("#m-live").className = m === "live" ? "on" : "";
  $("#m-demo").setAttribute("aria-pressed", m === "demo");
  $("#m-live").setAttribute("aria-pressed", m === "live");
  if (m === "live" && API.ok && !LIVE.d) {
    $("#pill").textContent = "Connected · loading…";
    const d = await getJSON("api/v1/bootstrap?mode=live", 15000);
    if (d) {
      LIVE.d = d;
      LIVE.days = d.live_window ? d.live_window.days : 0;
      LIVE.sp = d.live_window ? d.live_window.species_days : 0;
      LIVE.n = SETS.reduce((s, [k]) => s + (d[k] || []).length, 0);
      useSources(d);
    }
    if (mode !== "live") return;
  }
  useData(m === "live" ? LIVE.d || {} : DEMO);
  render();
}
boot();
