const CH = [
  {
    k: "",
    c: "hero",
    h: "Nature is changing everywhere. Most of it is hard to see.",
    t: "Satellites flag change all the time. The hard part is knowing which detections are signals, which are noise, and which have been checked on the ground.",
  },
  {
    k: "UT",
    h: "Where mountains, roads and rivers share a valley",
    t: "A vegetation decline beside a road corridor is a question to ask, not a verdict. Here, alerts sit next to infrastructure and restoration work.",
  },
  {
    k: "NL",
    h: "A small country making large water decisions",
    t: "Wetland rewetting and farmland intensification pull on the same ground. A water-level anomaly needs hydrology data before it means anything.",
  },
  {
    k: "AM",
    h: "Big detections, a long verification queue",
    t: "Tree-cover loss and fire signals appear in the same frame. The size of a detection says nothing about its cause or its legality.",
  },
  {
    k: "ID",
    h: "Mangroves, peat and fire on one coastline",
    t: "Peat and mangroves store carbon and buffer coasts. Fire hotspots and pond expansion are signals to corroborate, not conclusions.",
  },
  {
    k: "EA",
    h: "Savannah that browns and floods",
    t: "Grassland browning can be drought, grazing or land-use change. Ground truth is what separates them.",
  },
];
function storyView() {
  const M = [...AL, ...RE, ...HI, ...BI];
  window._M = M;
  const chs = CH.map((c, i) => {
    const a = AL.filter((x) => !c.k || x.rk === c.k),
      r = RE.filter((x) => !c.k || x.rk === c.k),
      e = EV.filter(
        (x) =>
          (!c.k || x.rk === c.k) && (x.status === "Field verified" || x.status === "Scientifically reviewed"),
      );
    return `<section class="chap ${c.c || ""} ${i ? "" : "on"}" data-k="${c.k}"><h2>${c.h}</h2><p>${c.t}</p><div class="stats"><div><b>${a.length}</b><span>alerts</span></div><div><b>${HAN(a)}</b><span>hectares flagged</span></div><div><b>${e.length}</b><span>checked on the ground or reviewed</span></div></div></section>`;
  }).join("");
  const cols = ["var(--am)", "var(--bl)", "var(--gr)", "#8fd6a8", "var(--rd)"],
    fv = EV.filter((x) => x.status === "Field verified" || x.status === "Scientifically reviewed").length;
  const lad = `<section class="chap" data-k=""><h2>Only ${fv} of ${EV.length} evidence records have been checked</h2><p>Every record climbs a ladder. Most stop at the first rung.</p><div class="lad">${ST.map(
    (x, i) => {
      const n = EV.filter((y) => y.status === x).length;
      return `<div><span>${x}</span><span style="color:${cols[i]}"><i style="width:${(n / EV.length) * 100 * 2.2}%;min-width:3px"></i></span><b>${n}</b></div>`;
    },
  ).join("")}</div></section>`;
  const rp = `<section class="chap" data-k=""><h2>Progress is not recovery</h2><p>Planting progress is not ecological recovery. Outcomes need vegetation structure, survival and species evidence.</p><div style="margin-top:12px">${RE.slice()
    .sort((a, b) => b.prog - a.prog)
    .slice(0, 6)
    .map(
      (r) =>
        `<div class="rp">${r.name} <span style="color:var(--mu)">${r.region}</span><div class="pg"><i style="width:${r.prog}%"></i></div><span class="tag">Field checks: ${r.field}</span> <span style="color:var(--mu)">${r.prog}% of plan</span></div>`,
    )
    .join(
      "",
    )}</div><div style="margin-top:14px;display:flex;gap:8px;flex-wrap:wrap"><button class="btn" data-go="1">Explore alerts</button><button class="btn" data-go="5">Open evidence registry</button></div></section>`;
  return `<div class="story"><div class="stk"><svg id="sm" class="map" viewBox="${WV.join(" ")}" role="group" aria-label="Story map"><path id="sw" class="land" d="${WORLD}"/>${Object.keys(
    REGD,
  )
    .map((k) => `<path class="land reg" data-k="${k}" d="${REGD[k]}"/>`)
    .join("")}<g id="smk">${marks(M, 1)}</g>${Object.keys(R)
    .map((k) => `<g class="sx" data-k="${k}">${extras(k)}</g>`)
    .join("")}</svg>${lg()}</div><div>${chs}${lad}${rp}</div></div>`;
}
function initStory() {
  const svg = $("#sm");
  if (!svg) return;
  const chs = [...document.querySelectorAll(".chap")],
    mks = [...svg.querySelectorAll("#smk .mk")],
    regs = [...svg.querySelectorAll(".reg")],
    sxs = [...svg.querySelectorAll(".sx")],
    sw = $("#sw"),
    rm = matchMedia("(prefers-reduced-motion:reduce)").matches;
  let cur = WV.slice(),
    raf = 0,
    tm = 0,
    act = 0,
    tick = 0;
  const fac = (w) => 1 + 0.7 * Math.min(1, (1000 - w) / 500),
    ease = (t) => (1 - Math.cos(Math.PI * t)) / 2;
  const paint = () => {
    svg.setAttribute("viewBox", cur.map((v) => +v.toFixed(3)).join(" "));
    const sc = (cur[2] / 1000) * fac(cur[2]);
    mks.forEach((m) => m.setAttribute("transform", `translate(${m.dataset.x} ${m.dataset.y}) scale(${sc})`));
  };
  const go = (k) => {
    const to = vbFor(k),
      f = cur.slice();
    clearTimeout(tm);
    cancelAnimationFrame(raf);
    sw.classList.remove("off");
    sxs.forEach((g) => g.classList.remove("on"));
    mks.forEach((m) => m.classList.toggle("dim", !!k && m.dataset.rk !== k));
    regs.forEach((r) => r.classList.toggle("on", r.dataset.k === k));
    const dur = rm ? 0 : Math.min(1900, 950 + Math.hypot(to[0] - f[0], to[1] - f[1]) * 1.1),
      t0 = performance.now(),
      L = (v) => Math.log(v),
      fc = [f[0] + f[2] / 2, f[1] + f[3] / 2],
      tc = [to[0] + to[2] / 2, to[1] + to[3] / 2];
    const step = (n) => {
      const e = dur ? Math.min(1, (n - t0) / dur) : 1,
        q = ease(e),
        w = Math.exp(L(f[2]) + (L(to[2]) - L(f[2])) * q),
        h = Math.exp(L(f[3]) + (L(to[3]) - L(f[3])) * q),
        cx = fc[0] + (tc[0] - fc[0]) * q,
        cy = fc[1] + (tc[1] - fc[1]) * q;
      cur = [cx - w / 2, cy - h / 2, w, h];
      paint();
      if (e < 1) raf = requestAnimationFrame(step);
      else if (k) {
        sw.classList.add("off");
        sxs.forEach((g) => g.classList.toggle("on", g.dataset.k === k));
      }
    };
    raf = requestAnimationFrame(step);
  };
  const pick = () => {
    tick = 0;
    const mid = innerHeight * (innerWidth <= 800 ? 0.64 : 0.5);
    let b = 0,
      bd = 1e9;
    chs.forEach((c, i) => {
      const r = c.getBoundingClientRect(),
        d = Math.abs((r.top + r.bottom) / 2 - mid);
      if (d < bd) {
        bd = d;
        b = i;
      }
    });
    if (b !== act) {
      act = b;
      chs.forEach((c, i) => c.classList.toggle("on", i === b));
      go(chs[b].dataset.k);
    }
  };
  const onS = () => {
    if (!tick) tick = requestAnimationFrame(pick);
  };
  addEventListener("scroll", onS, { passive: true });
  addEventListener("resize", onS);
  window._cl = () => {
    removeEventListener("scroll", onS);
    removeEventListener("resize", onS);
    cancelAnimationFrame(raf);
    cancelAnimationFrame(tick);
    clearTimeout(tm);
  };
  svg.onclick = (e) => {
    const t = e.target.closest("[data-id]");
    if (t) openD(t.dataset.id);
  };
  svg.onkeydown = (e) => {
    const t = e.target.closest("[data-id]");
    if (t && e.key === "Enter") openD(t.dataset.id);
  };
  document.querySelectorAll("[data-go]").forEach(
    (b) =>
      (b.onclick = () => {
        tab = +b.dataset.go;
        F = { c: "", e: "", s: "", q: "", d1: "", d2: "" };
        render();
        scrollTo(0, 0);
      }),
  );
  pick();
}
