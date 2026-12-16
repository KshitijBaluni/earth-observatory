const NAVORDER = [8, 10, 0, 1, 2, 3, 4, 5, 6, 7];
const TABS = [
  "Global Overview",
  "Earth Monitor",
  "Restoration",
  "Human Impact",
  "Biodiversity",
  "Evidence Registry",
  "Data Sources",
  "Methodology",
  "Story",
  "Planning & Phases",
  "3D Globe",
];
let tab = 8,
  mode = "demo",
  F = { c: "", e: "", s: "", q: "", d1: "", d2: "" };
/* Live sources (e.g. FIRMS) give no area, so sums show "—" rather than a misleading 0. */
const HAN = (a) => (a.some((x) => x.ha != null) ? Math.round(a.reduce((t, x) => t + (x.ha || 0), 0)) : "—");
/* Live sources can return hundreds of detections per region. The 3D terrain shows at most one marker per 10x10 grid cell (highest confidence). */
const thin = (a, k) => {
  if (a.length <= 80) return a;
  const r = vbFor(k),
    m = new Map();
  a.forEach((t) => {
    const e = P(t.lon, t.lat),
      c = Math.floor(((e[0] - r[0]) / r[2]) * 10) + "," + Math.floor(((e[1] - r[1]) / r[3]) * 10),
      o = m.get(c);
    if (!o || (t.conf || 0) > (o.conf || 0)) m.set(c, t);
  });
  return [...m.values()];
};
const inVB = (t, k) => {
  const r = vbFor(k),
    e = P(t.lon, t.lat),
    n = (e[0] - r[0]) / r[2],
    o = (e[1] - r[1]) / r[3];
  return n >= 0 && n <= 1 && o >= 0 && o <= 1;
};
/* Users who ask for reduced motion get no auto-rotation on the globe (they can still turn it on). */
const RM = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const $ = (s) => document.querySelector(s),
  esc = (s) =>
    String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const sc = (s) => "s" + (ST.indexOf(s) + 1);
function flt(a) {
  return a.filter(
    (x) =>
      (!F.c || x.rk === F.c) &&
      (!F.e || (x.eco || "").toLowerCase().includes(F.e.toLowerCase())) &&
      (!F.s || x.status === F.s) &&
      (!F.q || JSON.stringify(x).toLowerCase().includes(F.q.toLowerCase())) &&
      (!F.d1 || !x.date || x.date >= F.d1) &&
      (!F.d2 || !x.date || x.date <= F.d2),
  );
}
function csv(rows, name) {
  if (!rows.length) return;
  const ks = Object.keys(rows[0]).filter(
    (k) =>
      !["rk", "kind", "ndvi"].includes(k) && (typeof rows[0][k] !== "object" || Array.isArray(rows[0][k])),
  );
  const t = [
    ks.join(","),
    ...rows.map((r) => ks.map((k) => '"' + String(r[k] ?? "").replace(/"/g, '""') + '"').join(",")),
  ].join("\n");
  const b = new Blob([t], { type: "text/csv" }),
    a = document.createElement("a");
  a.href = URL.createObjectURL(b);
  a.download = name + "_demo.csv";
  a.click();
}
