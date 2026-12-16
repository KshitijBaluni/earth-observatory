const P = (lon, lat) => {
  lat = Math.max(Math.min(lat, 82), -80);
  return [
    ((lon + 180) / 360) * 1000,
    500 - 159.155 * Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360)),
  ];
};
const WV = [0, 130, 1000, 560];
function vbFor(k) {
  if (!k) return WV;
  const b = BB[k],
    a = P(b[0], b[3]),
    c = P(b[2], b[1]);
  return [a[0], a[1], c[0] - a[0], c[1] - a[1]];
}
function marks(items, s) {
  return items
    .map((a) => {
      const id = `data-id="${a.id}" tabindex="0" role="button" aria-label="${a.id}"`,
        [x, y] = P(a.lon, a.lat);
      let g;
      if (a.kind === "alert") {
        const r = 3 + Math.sqrt(a.ha) * 0.35;
        g = `<circle r="${r * 2}" fill="var(--am)" opacity=".2"/><circle r="${r}" fill="var(--am)" stroke="var(--bg)" stroke-width=".6"/>${a.status === "Unresolved" ? `<circle class="pulse" r="${r}" fill="none" stroke="var(--rd)" stroke-width="1.2"/>` : ""}`;
      } else if (a.kind === "restoration")
        g = `<circle r="3.2" fill="var(--bg)" stroke="var(--gr)" stroke-width="1.6"/>`;
      else if (a.kind === "human")
        g = `<rect x="-2.4" y="-2.4" width="4.8" height="4.8" transform="rotate(45)" fill="var(--rd)"/>`;
      else g = `<circle r="1.9" fill="var(--bl)" stroke="var(--bg)" stroke-width=".4"/>`;
      return `<g ${id} class="mk" data-rk="${a.rk}" data-x="${x}" data-y="${y}" transform="translate(${x} ${y}) scale(${s})"><circle r="6" fill="transparent"/>${g}</g>`;
    })
    .join("");
}
const lg = () =>
  mode === "live"
    ? LG.replace(
        "Points are illustrative demo locations, not findings.",
        "Points are live satellite detections: indicators, not findings.",
      )
    : LG;
const LG = `<div class="lg"><span><i style="background:var(--am)"></i>Alert (size = area)</span><span><i class="ring" style="border-color:var(--gr)"></i>Restoration</span><span><i class="dia"></i>Human impact</span><span><i style="background:var(--bl)"></i>Biodiversity</span></div><p style="font-size:12px;color:var(--mu);margin:6px 0 0">Boundaries: Natural Earth (public domain), Web Mercator. Points are illustrative demo locations, not findings.</p>`;
const LBL = {
  UT: [
    ["Nepal", 81.2, 29.16],
    ["India", 78.63, 30.06],
    ["China", 80.82, 31.03],
  ],
  NL: [
    ["Netherlands", 5.49, 52.09],
    ["Germany", 7.17, 52.09],
    ["Belgium", 4.19, 51.04],
  ],
  AM: [
    ["Venezuela", -65.9, 3.1],
    ["Suriname", -55.93, 3.65],
    ["Peru", -74.9, -7.03],
    ["Guyana", -58.56, 3.35],
    ["France", -53.03, 3.8],
    ["Ecuador", -75.63, -0.82],
    ["Colombia", -72.87, 0.63],
    ["Brazil", -59.03, -4.37],
    ["Bolivia", -67.04, -11.86],
  ],
  ID: [
    ["Thailand", 101.55, 6.07],
    ["Malaysia", 102.08, 3.92],
    ["Indonesia", 113.35, 0.1],
  ],
  EA: [
    ["Zambia", 29.98, -8.59],
    ["Uganda", 32.68, 1.33],
    ["Tanzania", 34.24, -5.02],
    ["S. Sudan", 31.26, 4.76],
    ["Somalia", 41.98, 1.8],
    ["Rwanda", 29.97, -1.91],
    ["Kenya", 37.53, 0.44],
    ["Ethiopia", 39.4, 4.76],
    ["Dem. Rep. Congo", 28.57, -2.16],
    ["Burundi", 29.91, -3.38],
  ],
};
function extras(k) {
  const z = vbFor(k)[2] / 1000;
  let o = (LBL[k] || [])
    .map((l) => {
      const [x, y] = P(l[1], l[2]);
      return `<text x="${x}" y="${y}" text-anchor="middle" style="font-size:${15 * z}px;fill:var(--mu);opacity:.8;paint-order:stroke;stroke:var(--land);stroke-width:${3 * z}px">${l[0]}</text>`;
    })
    .join("");
  if (k === "UT") {
    const a = P(77.6, 31.3),
      c = P(81.1, 28.7);
    o += `<rect x="${a[0]}" y="${a[1]}" width="${c[0] - a[0]}" height="${c[1] - a[1]}" fill="none" stroke="var(--gr)" stroke-dasharray="4 3" style="vector-effect:non-scaling-stroke"/><text x="${a[0] + 0.3}" y="${c[1] - 0.3}" style="font-size:${14 * z}px;fill:var(--gr)">Approximate pilot extent</text>`;
  }
  return o;
}
function mapSvg(items, k) {
  const vb = vbFor(k),
    z = vb[2] / 1000;
  let g = "";
  const st = k ? 5 : 30;
  for (let l = -180; l <= 180; l += st) {
    const x = ((l + 180) / 360) * 1000;
    g += `M${x} 0V800`;
  }
  for (let l = -80; l <= 80; l += st) {
    const y = P(0, l)[1];
    g += `M0 ${y}H1000`;
  }
  let ex = "";
  if (!k)
    ex = Object.entries(R)
      .map(([c, v]) => {
        const [x, y] = P(v[3], v[2]);
        return `<circle cx="${x}" cy="${y}" r="17" fill="none" stroke="var(--mu)" stroke-dasharray="3 3" style="vector-effect:non-scaling-stroke"/><text x="${x + 20}" y="${y - 14}" style="font-size:13px">${v[1]}</text>`;
      })
      .join("");
  if (k) ex = extras(k);
  return `<svg class="map" viewBox="${vb.join(" ")}" role="img" aria-label="Map of illustrative observation points"><path class="grat" d="${g}"/><path class="land" d="${k ? REGD[k] : WORLD}"/>${ex}${marks(items, k ? z * 1.7 : z)}</svg>${lg()}`;
}
function donutBlock(e) {
  const t = e.length || 1,
    C = 251.3,
    cols = ["var(--am)", "var(--bl)", "var(--gr)", "#8fd6a8", "var(--rd)"];
  let a = 0;
  const arcs = ST.map((s, i) => {
    const n = e.filter((x) => x.status === s).length,
      l = (n / t) * C,
      o = `<circle cx="60" cy="60" r="40" fill="none" stroke="${cols[i]}" stroke-width="16" stroke-dasharray="${l} ${C - l}" stroke-dashoffset="${-a}"/>`;
    a += l;
    return o;
  }).join("");
  return `<div style="display:flex;gap:16px;align-items:center;flex-wrap:wrap"><svg viewBox="0 0 120 120" width="120" height="120" role="img" aria-label="Evidence by status"><g transform="rotate(-90 60 60)">${arcs}</g><text x="60" y="66" text-anchor="middle" style="fill:var(--tx);font:600 22px Georgia,serif">${e.length}</text></svg><div style="font-size:13px">${ST.map((s, i) => `<div><i style="display:inline-block;width:10px;height:10px;border-radius:2px;background:${cols[i]};margin-right:6px"></i>${s}: <b>${e.filter((x) => x.status === s).length}</b></div>`).join("")}</div></div>`;
}
