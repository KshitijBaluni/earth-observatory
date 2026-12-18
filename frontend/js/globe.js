const { globeView: globeView, initGlobe: initGlobe } = (() => {
  const t = (t, e, n) => {
      const a = Math.max(0, Math.min(1, (n - t) / (e - t)));
      return a * a * (3 - 2 * a);
    },
    e = (t, e, n) => t + (e - t) * n;
  function n(t, e, n) {
    let a = Math.imul(0 | t, 374761393) ^ Math.imul(0 | e, 668265263) ^ Math.imul(0 | n, 1274126177);
    return ((a = Math.imul(a ^ (a >>> 13), 1103515245)), ((a ^ (a >>> 16)) >>> 0) / 4294967295);
  }
  function a(t, e, a) {
    const o = Math.floor(t),
      i = Math.floor(e),
      s = t - o,
      r = e - i,
      l = s * s * (3 - 2 * s),
      c = r * r * (3 - 2 * r),
      h = n(o, i, a),
      d = n(o + 1, i, a),
      p = n(o, i + 1, a);
    return h + (d - h) * l + (p - h) * c + (h - d - p + n(o + 1, i + 1, a)) * l * c;
  }
  function o(t, e, n, o) {
    let i = 0,
      s = 0.5,
      r = 1,
      l = 0;
    for (let c = 0; c < n; c++) ((i += s * a(t * r, e * r, o + 7 * c)), (l += s), (r *= 2.03), (s *= 0.5));
    return i / l;
  }
  function i(t, e, n, o) {
    let i = 0,
      s = 0.5,
      r = 1,
      l = 0;
    for (let c = 0; c < n; c++) {
      const n = 1 - Math.abs(2 * a(t * r, e * r, o + 5 * c) - 1);
      ((i += s * n * n), (l += s), (r *= 2.1), (s *= 0.5));
    }
    return i / l;
  }
  function s(t, a, o) {
    const i = Math.floor(t),
      s = Math.floor(a),
      r = Math.floor(o),
      l = t - i,
      c = a - s,
      h = o - r,
      d = l * l * (3 - 2 * l),
      p = c * c * (3 - 2 * c),
      E = h * h * (3 - 2 * h),
      M = (t, e, a) => n(i + t, s + e, r + a + 977);
    return e(
      e(e(M(0, 0, 0), M(1, 0, 0), d), e(M(0, 1, 0), M(1, 1, 0), d), p),
      e(e(M(0, 0, 1), M(1, 0, 1), d), e(M(0, 1, 1), M(1, 1, 1), d), p),
      E,
    );
  }
  let r = null;
  const l = () => r || (r = new Path2D(WORLD)),
    c = (t, e, n) => {
      const a = (t * Math.PI) / 180,
        o = (e * Math.PI) / 180;
      return new THREE.Vector3(
        n * Math.cos(a) * Math.cos(o),
        n * Math.sin(a),
        -n * Math.cos(a) * Math.sin(o),
      );
    },
    h = [
      [84, 30, 14, 6, 1],
      [90, 33, 14, 5, 0.8],
      [-72, -18, 3, 22, 1],
      [-71, -40, 3, 12, 0.8],
      [-73, 6, 3, 8, 0.7],
      [-112, 46, 8, 10, 0.7],
      [-121, 38, 3, 7, 0.5],
      [10, 46.5, 6, 2.4, 0.6],
      [44, 40, 7, 3, 0.5],
      [70, 38, 10, 4, 0.8],
      [37, 3, 4, 10, 0.5],
      [138, -5, 8, 3, 0.6],
      [100, 28, 6, 6, 0.6],
    ],
    d = [
      [15, 23, 26, 8, 1],
      [45, 25, 10, 7, 1],
      [100, 42, 12, 4, 0.7],
      [134, -25, 14, 8, 0.9],
      [-112, 33, 8, 5, 0.7],
      [22, -24, 8, 5, 0.6],
      [68, 28, 8, 6, 0.6],
      [-70, -26, 3, 8, 0.6],
    ],
    p = (t, e, n) => {
      let a = 0;
      for (const o of t) {
        const t = (e - o[0]) / o[2],
          i = (n - o[1]) / o[3];
        a += o[4] * Math.exp(-(t * t + i * i));
      }
      return Math.min(1, a);
    };
  function E(t, e, n, a) {
    const o = new Float32Array(t.length),
      i = new Float32Array(t.length),
      s = 2 * a + 1;
    for (let i = 0; i < n; i++) {
      let n = 0;
      for (let o = -a; o <= a; o++) n += t[i * e + Math.max(0, Math.min(e - 1, o))];
      for (let r = 0; r < e; r++)
        ((o[i * e + r] = n / s),
          (n += t[i * e + Math.min(e - 1, r + a + 1)] - t[i * e + Math.max(0, r - a)]));
    }
    for (let t = 0; t < e; t++) {
      let r = 0;
      for (let i = -a; i <= a; i++) r += o[Math.max(0, Math.min(n - 1, i)) * e + t];
      for (let l = 0; l < n; l++)
        ((i[l * e + t] = r / s),
          (r += o[Math.min(n - 1, l + a + 1) * e + t] - o[Math.max(0, l - a) * e + t]));
    }
    return i;
  }
  function M(t, e, n) {
    const a = document.createElement("canvas");
    ((a.width = e), (a.height = n));
    const o = a.getContext("2d"),
      i = new ImageData(t, e, n);
    return (o.putImageData(i, 0, 0), new THREE.CanvasTexture(a));
  }
  const u = (() => {
    let t = null;
    return () => {
      if (t) return t;
      const e = document.createElement("canvas");
      e.width = e.height = 64;
      const n = e.getContext("2d"),
        a = n.createRadialGradient(32, 32, 0, 32, 32, 32);
      return (
        a.addColorStop(0, "rgba(255,255,255,1)"),
        a.addColorStop(0.4, "rgba(255,255,255,.35)"),
        a.addColorStop(1, "rgba(255,255,255,0)"),
        (n.fillStyle = a),
        n.fillRect(0, 0, 64, 64),
        (t = new THREE.CanvasTexture(e))
      );
    };
  })();
  const m = 14263361,
    f = 14248539,
    g = 6274943,
    y = 14248539,
    w = 6002116;
  return {
    globeView: function () {
      return `<div class="gv" id="gv"><canvas id="gc" tabindex="0" role="application" aria-roledescription="3D view" aria-label="3D globe" aria-describedby="gkh ghud"></canvas><p class="sr" id="gkh">Arrow keys orbit, plus and minus zoom.</p>\n<div class="gld" id="gld">Building 3D globe…</div>\n<div class="gtop"><div class="gtl"><div class="gchips" id="gregs">${Object.entries(
        R,
      )
        .map(([t, e]) => `<button class="gchip" data-k="${t}">${e[1]}</button>`)
        .join(
          "",
        )}</div></div>\n<div class="gtr" id="glay"><button class="gchip on" data-l="al" aria-pressed="true"><i style="background:var(--am)"></i>Alerts</button><button class="gchip on" data-l="re" aria-pressed="true"><i style="background:var(--gr)"></i>Restoration</button><button class="gchip on" data-l="hu" aria-pressed="true"><i style="background:var(--rd)"></i>Human impact</button><button class="gchip on" data-l="bi" aria-pressed="true"><i style="background:var(--bl)"></i>Biodiversity</button><button class="gchip on" data-l="cl" aria-pressed="true">Clouds</button><button class="gchip${RM() ? "" : " on"}" data-l="spin" aria-pressed="${!RM()}">Auto-rotate</button></div></div>\n<div class="glbls" id="glbls">${Object.entries(
        R,
      )
        .map(([t, e]) => `<button class="glb" data-k="${t}">${e[1]}</button>`)
        .join(
          "",
        )}</div>\n<div class="gbr" id="gctl" hidden><label>Relief <input type="range" id="gex" min="0.6" max="2.6" step="0.1" value="1.4"></label><button class="gchip" id="gback">← Globe</button></div>\n<div class="gpanel" id="gpanel" hidden></div>\n<div class="gbl" id="ghud"></div><div class="gtip" id="gtip"></div><div class="gfade" id="gfade"></div></div>`;
    },
    initGlobe: function () {
      const a = $("#gv"),
        r = $("#gc"),
        b = $("#gld"),
        T = (t) => {
          ((b.textContent = t), (b.style.display = "flex"));
        };
      if (!window.THREE) return T("3D could not load: the three.js library is blocked or offline.");
      let H;
      try {
        H = new THREE.WebGLRenderer({ canvas: r, antialias: !0 });
      } catch (t) {
        return T("3D needs WebGL, which is not available in this browser.");
      }
      (H.setPixelRatio(Math.min(devicePixelRatio || 1, 2)), H.setClearColor(263949, 1));
      const v = {
        mode: "globe",
        yaw: 0,
        pitch: 0,
        vy: 0,
        vp: 0,
        drag: !1,
        spin: !RM(),
        fly: null,
        dist: 3.6,
        distT: 3.6,
        reg: null,
        L: { al: 1, re: 1, hu: 1, bi: 1, cl: 1 },
        ex: 1.4,
        busy: !1,
        hover: null,
        fm: null,
      };
      let x = 0,
        k = !0,
        A = null;
      const G = [],
        L = (t, e) => G.push(setTimeout(t, e)),
        B = new THREE.Scene(),
        C = new THREE.PerspectiveCamera(42, 1, 0.05, 100),
        I = new THREE.Group();
      B.add(I);
      {
        const t = 1500,
          e = new Float32Array(3 * t);
        for (let n = 0; n < t; n++) {
          const t = 2 * Math.random() - 1,
            a = 6.283 * Math.random(),
            o = Math.sqrt(1 - t * t),
            i = 50 + 20 * Math.random();
          ((e[3 * n] = i * o * Math.cos(a)), (e[3 * n + 1] = i * t), (e[3 * n + 2] = i * o * Math.sin(a)));
        }
        const n = new THREE.BufferGeometry();
        (n.setAttribute("position", new THREE.BufferAttribute(e, 3)),
          B.add(
            new THREE.Points(
              n,
              new THREE.PointsMaterial({ color: 11189213, size: 0.16, transparent: !0, opacity: 0.8 }),
            ),
          ));
      }
      B.add(new THREE.AmbientLight(6979496, 0.6));
      const S = new THREE.DirectionalLight(16773853, 1.3);
      let D, z;
      (S.position.set(-4, 2.2, 4), B.add(S));
      const F = [],
        j = { al: new THREE.Group(), re: new THREE.Group(), hu: new THREE.Group(), bi: new THREE.Group() };
      (Object.values(j).forEach((t) => I.add(t)),
        B.add(
          new THREE.Mesh(
            new THREE.SphereGeometry(1.14, 64, 48),
            new THREE.ShaderMaterial({
              vertexShader:
                "varying vec3 vN;void main(){vN=normalize(normalMatrix*normal);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}",
              fragmentShader:
                "varying vec3 vN;void main(){float i=pow(0.72-dot(vN,vec3(0.0,0.0,1.0)),3.0);gl_FragColor=vec4(0.30,0.62,1.0,1.0)*i;}",
              side: THREE.BackSide,
              blending: THREE.AdditiveBlending,
              transparent: !0,
              depthWrite: !1,
            }),
          ),
        ));
      const O = [];
      [
        { r: 1.28, inc: 98, sp: 0.9, c: 5231045, o: 0 },
        { r: 1.4, inc: 30, sp: 0.6, c: 15909198, o: 2 },
        { r: 1.2, inc: 78, sp: 1.15, c: 16748395, o: 4 },
      ].forEach((t) => {
        const e = new THREE.Group();
        ((e.rotation.x = (t.inc * Math.PI) / 180), (e.rotation.y = t.o));
        const n = [];
        for (let e = 0; e <= 128; e++) {
          const a = (e / 128) * 6.283;
          n.push(new THREE.Vector3(Math.cos(a) * t.r, 0, Math.sin(a) * t.r));
        }
        e.add(
          new THREE.Line(
            new THREE.BufferGeometry().setFromPoints(n),
            new THREE.LineBasicMaterial({ color: t.c, transparent: !0, opacity: 0.28 }),
          ),
        );
        const a = new THREE.Group();
        (a.add(
          new THREE.Mesh(
            new THREE.BoxGeometry(0.026, 0.018, 0.018),
            new THREE.MeshBasicMaterial({ color: 16777215 }),
          ),
        ),
          a.add(
            new THREE.Mesh(
              new THREE.BoxGeometry(0.07, 0.002, 0.02),
              new THREE.MeshBasicMaterial({ color: t.c }),
            ),
          ),
          e.add(a),
          B.add(e),
          O.push({ o: a, r: t.r, sp: t.sp, a: 6.28 * Math.random() }));
      });
      const U = new THREE.Scene(),
        W = new THREE.PerspectiveCamera(40, 1, 0.05, 200);
      {
        const t = document.createElement("canvas");
        ((t.width = 4), (t.height = 256));
        const e = t.getContext("2d"),
          n = e.createLinearGradient(0, 0, 0, 256);
        (n.addColorStop(0, "#0a1424"),
          n.addColorStop(0.6, "#17304f"),
          n.addColorStop(1, "#2c4a6e"),
          (e.fillStyle = n),
          e.fillRect(0, 0, 4, 256),
          (U.background = new THREE.CanvasTexture(t)));
      }
      U.add(new THREE.HemisphereLight(13623541, 4866096, 0.75));
      const q = new THREE.DirectionalLight(16773336, 0.95);
      (q.position.set(-6, 9, 5), U.add(q));
      const V = { az: 0.5, pol: 1, dist: 13.5, tx: 0, ty: 0.3, tz: 0, auto: !RM() },
        N = (t) => 0.45 + 0.12 * Math.sin(7 * t + 1) + 0.05 * Math.sin(17 * t),
        X = (t) => 0.55 + 0.1 * Math.sin(6 * t) + 0.05 * Math.sin(15 * t + 1);
      function Y(a, s) {
        const r = vbFor(a),
          c = r[3] / r[2],
          h = 10,
          d = h * c,
          p = 180,
          M = Math.max(60, Math.round(p * c)),
          y = 181 * (M + 1),
          w = 300,
          b = Math.max(60, Math.round(w * c)),
          R = document.createElement("canvas");
        ((R.width = w), (R.height = b));
        const T = R.getContext("2d");
        (T.setTransform(w / r[2], 0, 0, b / r[3], (-r[0] * w) / r[2], (-r[1] * b) / r[3]),
          (T.fillStyle = "#fff"),
          T.fill(l()));
        const H = T.getImageData(0, 0, w, b).data;
        let v = new Float32Array(w * b);
        for (let t = 0; t < v.length; t++) v[t] = H[4 * t + 3] / 255;
        v = E(E(v, w, b, "ID" === a ? 7 : 4), w, b, "ID" === a ? 7 : 4);
        const x = (t, n) =>
            "UT" === a
              ? 1
              : (function (t, n, a, o, i) {
                  const s = Math.max(0, Math.min(n - 1.001, o * (n - 1))),
                    r = Math.max(0, Math.min(a - 1.001, i * (a - 1))),
                    l = 0 | s,
                    c = 0 | r,
                    h = s - l,
                    d = r - c,
                    p = c * n + l;
                  return e(e(t[p], t[p + 1], h), e(t[p + n], t[p + n + 1], h), d);
                })(v, w, b, t, n),
          k = new Float32Array(y),
          A = new Float32Array(y),
          G = new Float32Array(y);
        let L = -50;
        for (let n = 0; n <= M; n++)
          for (let r = 0; r <= p; r++) {
            const l = r / p,
              h = n / M,
              d = x(l, h),
              E = h * c,
              u = 181 * n + r;
            let m = 0,
              f = 0;
            if ("UT" === a) {
              const n = 1 - h,
                a = 0.2 + 0.8 * t(0, 0.9, n);
              m = 0.1 + 1.55 * i(4.2 * l, 4.2 * E, 5, 11) * a + 0.28 * o(2.2 * l, 2.2 * E, 4, 3) * a;
              const s = Math.abs(l - N(h)),
                r = Math.exp(-Math.pow(s / 0.04, 2));
              ((m = e(m, 0.05 + 0.32 * n * n, 0.9 * r)), (f = r));
            } else if ("NL" === a) {
              L = 0;
              const n = 0.03 + 0.022 * o(9 * l, 9 * E, 3, 5),
                a = Math.exp(-Math.pow((d - 0.5) / 0.12, 2));
              m = e(-0.16, n, t(0.38, 0.62, d)) + 0.045 * a * t(0.3, 0.6, d);
              d > 0.6 && ((30 * l) % 1 < 0.06 || (30 * E) % 1 < 0.06) && ((m -= 0.012), (f = 1));
            } else if ("AM" === a) {
              const t = 0.05 + 0.16 * o(3 * l, 3 * E, 4, 6),
                n = Math.abs(h - X(l)),
                a = Math.exp(-Math.pow(n / 0.045, 2));
              ((m = e(t, 0.02, 0.85 * a)), (f = a));
            } else if ("ID" === a) {
              L = 0;
              const n = t(0.55, 0.95, d),
                a = o(4 * l, 4 * E, 5, 8);
              ((m = e(-0.22, 0.03 + 0.34 * a * n + 0.02, t(0.3, 0.5, d))),
                (f = t(0.3, 0.5, d) * (1 - t(0.5, 0.7, d))));
            } else {
              const e = t(0.58, 0.9, l),
                n = Math.exp(-Math.pow((l - 0.4) / 0.045, 2));
              ((m =
                0.12 +
                0.28 * o(3 * l, 3 * E, 4, 7) +
                0.5 * e * (0.6 + 0.4 * o(5 * l, 5 * E, 3, 2)) -
                0.2 * n),
                (L = -0.02),
                (f = n));
              m -= 0.14 * Math.exp(-(Math.pow((l - 0.42) / 0.12, 2) + Math.pow((h - 0.55) / 0.17, 2)));
            }
            ((k[u] = m * s), (A[u] = f), (G[u] = d));
          }
        const B = L * ("EA" === a ? s : 1),
          C = new THREE.PlaneGeometry(h, d, p, M);
        C.rotateX(-Math.PI / 2);
        const I = C.attributes.position,
          S = new Float32Array(3 * y);
        for (let t = 0; t < y; t++) I.setY(t, k[t]);
        C.computeVertexNormals();
        const D = (t, n) => {
            const a = Math.max(0, Math.min(1, (t + 5) / h)) * p,
              o = Math.max(0, Math.min(1, (n + d / 2) / d)) * M,
              i = Math.min(179, 0 | a),
              s = Math.min(M - 1, 0 | o),
              r = a - i,
              l = o - s,
              c = 181 * s + i;
            return e(e(k[c], k[c + 1], r), e(k[c + p + 1], k[c + p + 2], r), l);
          },
          $ = h / p,
          z = d / M,
          F = new Float32Array(y);
        for (let t = 0; t <= M; t++)
          for (let e = 0; e <= p; e++) {
            const n = 181 * t + e,
              a = k[181 * t + Math.max(0, e - 1)],
              o = k[181 * t + Math.min(p, e + 1)],
              i = k[181 * Math.max(0, t - 1) + e],
              s = k[181 * Math.min(M, t + 1) + e];
            F[n] = Math.hypot((o - a) / (2 * $), (s - i) / (2 * z));
          }
        const j = [];
        thin(
          AL.filter((t) => t.rk === a && inVB(t, a)),
          a,
        ).forEach((t) => {
          const e = P(t.lon, t.lat),
            n = (e[0] - r[0]) / r[2],
            a = (e[1] - r[1]) / r[3];
          j.push({
            x: (n - 0.5) * h,
            z: (a - 0.5) * d,
            r: /Forest|Land/.test(t.cat)
              ? 0.12 + 0.011 * Math.sqrt(t.ha)
              : /Fire/.test(t.cat)
                ? 0.1 + 0.006 * Math.sqrt(t.ha)
                : 0,
            f: /Fire/.test(t.cat),
          });
        });
        const O = [214, 200, 150],
          U = [
            [118, 160, 70],
            [140, 170, 80],
            [170, 160, 80],
            [100, 140, 66],
            [150, 125, 80],
          ],
          W = [
            [4.9, 52.37],
            [4.48, 51.92],
            [5.12, 52.09],
            [4.3, 52.08],
          ].map((t) =>
            ((t, e) => {
              const n = P(t, e);
              return [(n[0] - r[0]) / r[2], (n[1] - r[1]) / r[3]];
            })(t[0], t[1]),
          );
        for (let e = 0; e <= M; e++)
          for (let i = 0; i <= p; i++) {
            const r = 181 * e + i,
              l = i / p,
              E = e / M,
              u = E * c,
              m = k[r] / s,
              f = F[r] / s,
              g = G[r],
              y = A[r],
              w = (l - 0.5) * h,
              b = (E - 0.5) * d;
            let R;
            const T = o(40 * l, 40 * u, 3, 1);
            if ("UT" === a)
              ((R = [46, 92, 54]),
                (R = Z(R, [66, 104, 60], t(0.3, 0.6, m))),
                (R = Z(R, [128, 120, 98], t(0.55, 0.95, m))),
                (R = Z(R, [242, 246, 250], t(1, 1.25, m + 0.12 * T))),
                (R = Z(R, [112, 102, 92], t(0.7, 1.4, f) * (1 - t(1.05, 1.3, m)))),
                (R = Z(R, [126, 146, 72], 0.7 * y * (1 - t(0.2, 0.35, m)))));
            else if ("NL" === a) {
              const e = n(Math.floor(30 * l), Math.floor(30 * u), 3);
              ((R = U[Math.floor(5 * e) % 5]),
                (R = Z(R, [0.9 * R[0], 0.9 * R[1], 0.9 * R[2]], T)),
                y && (R = Z(R, [70, 110, 140], 0.55)));
              let a = 0;
              for (const t of W)
                a = Math.max(
                  a,
                  Math.exp(-(Math.pow((l - t[0]) / 0.022, 2) + Math.pow((E - t[1]) / (0.022 / c), 2))),
                );
              R = Z(R, [132, 132, 136], 0.85 * a);
              t(0.5, 0.62, g);
              ((R = Z(R, O, 0.9 * Math.exp(-Math.pow((g - 0.5) / 0.07, 2)))),
                g < 0.45 && (R = Z([46, 84, 102], [18, 44, 70], t(0.45, 0, g))));
            } else if ("AM" === a)
              ((R = [30, 84, 42]),
                (R = Z(R, [22, 64, 36], T)),
                (R = Z(R, [74, 112, 62], 0.8 * y)),
                (R = Z(R, [176, 160, 110], y * t(0.7, 1, y) * 0.5)));
            else if ("ID" === a) {
              const e = Math.exp(-Math.pow((g - 0.5) / 0.13, 2));
              ((R = [44, 96, 54]),
                (R = Z(R, [66, 86, 52], 0.7 * t(0.6, 0.95, g) * (1 - t(0.12, 0.3, m)))),
                (R = Z(R, [24, 76, 60], 0.9 * e)),
                (R = Z(R, [40, 86, 48], 0.7 * T)),
                (R = Z(R, O, 0.7 * Math.exp(-Math.pow((g - 0.38) / 0.04, 2)))),
                g < 0.38 && (R = Z([46, 92, 104], [16, 40, 70], t(0.38, 0, g))));
            } else
              ((R = [190, 162, 92]),
                (R = Z(R, [170, 140, 80], T)),
                (R = Z(R, [96, 124, 66], 0.6 * t(0.5, 0.9, l) + 0.35 * y)),
                (R = Z(R, [132, 112, 92], t(0.6, 1.3, f))),
                (R = Z(R, [208, 196, 160], 0.6 * t(0.1, 0, m - (L / s) * 1))));
            m * s < B - 0.002 && "UT" !== a && "AM" !== a && (R = Z(R, [18, 44, 70], 0.6));
            for (const t of j)
              if (t.r) {
                const e = Math.hypot(w - t.x, b - t.z);
                if (e < t.r) {
                  const n = Math.pow(1 - e / t.r, 0.5);
                  R = Z(R, t.f ? [44, 34, 30] : [130, 98, 68], 0.9 * n);
                }
              }
            const H =
                k[181 * e + Math.max(0, i - 1)] +
                k[181 * e + Math.min(p, i + 1)] +
                k[181 * Math.max(0, e - 1) + i] +
                k[181 * Math.min(M, e + 1) + i],
              v = Math.max(0.7, Math.min(1.08, 1 - 1.6 * (H / 4 - k[r])));
            ((S[3 * r] = (R[0] / 255) * v),
              (S[3 * r + 1] = (R[1] / 255) * v),
              (S[3 * r + 2] = (R[2] / 255) * v));
          }
        C.setAttribute("color", new THREE.BufferAttribute(S, 3));
        const q = new THREE.Group(),
          V = new THREE.Mesh(C, new THREE.MeshLambertMaterial({ vertexColors: !0 }));
        q.add(V);
        {
          const t = [
              [...Array(181).keys()].map((t) => t),
              [...Array(181).keys()].map((t) => 181 * M + t),
              [...Array(M + 1).keys()].map((t) => 181 * t),
              [...Array(M + 1).keys()].map((t) => 181 * t + p),
            ],
            e = [],
            n = [],
            a = [];
          let o = 0;
          t.forEach((t) => {
            for (let i = 0; i < t.length; i++) {
              const s = t[i];
              e.push(I.getX(s), I.getY(s), I.getZ(s), I.getX(s), -0.6, I.getZ(s));
              (n.push(0.28, 0.22, 0.17, 0.18, 0.14, 0.1),
                i < t.length - 1 && a.push(o, o + 1, o + 2, o + 1, o + 3, o + 2),
                (o += 2));
            }
            o += 0;
            e.length;
          });
          const i = [];
          let s = 0;
          t.forEach((t) => {
            for (let e = 0; e < t.length - 1; e++) {
              const t = s + 2 * e;
              i.push(t, t + 1, t + 2, t + 1, t + 3, t + 2);
            }
            s += 2 * t.length;
          });
          const r = new THREE.BufferGeometry();
          (r.setAttribute("position", new THREE.Float32BufferAttribute(e, 3)),
            r.setAttribute("color", new THREE.Float32BufferAttribute(n, 3)),
            r.setIndex(i),
            r.computeVertexNormals(),
            q.add(
              new THREE.Mesh(r, new THREE.MeshLambertMaterial({ vertexColors: !0, side: THREE.DoubleSide })),
            ));
        }
        let Y = null;
        if (B > -40) {
          const t = new THREE.PlaneGeometry(h, d, 70, Math.max(20, Math.round(70 * c)));
          (t.rotateX(-Math.PI / 2),
            (Y = new THREE.Mesh(
              t,
              new THREE.MeshPhongMaterial({
                color: "EA" === a ? 3835560 : 2782376,
                transparent: !0,
                opacity: 0.8,
                shininess: 90,
                specular: 12572927,
              }),
            )),
            (Y.position.y = B),
            (Y.userData.base = Float32Array.from(t.attributes.position.array)),
            q.add(Y));
        }
        const Q = (t, e, n) => {
          const a = [],
            o = [];
          t.forEach((i, s) => {
            const r = t[Math.min(t.length - 1, s + 1)],
              l = t[Math.max(0, s - 1)],
              c = r[0] - l[0],
              h = r[1] - l[1],
              d = Math.hypot(c, h) || 1,
              p = (-h / d) * e,
              E = (c / d) * e,
              M = D(i[0], i[1]) + n;
            if ((a.push(i[0] + p, M, i[1] + E, i[0] - p, M, i[1] - E), s < t.length - 1)) {
              const t = 2 * s;
              o.push(t, t + 1, t + 2, t + 1, t + 3, t + 2);
            }
          });
          const i = new THREE.BufferGeometry();
          return (
            i.setAttribute("position", new THREE.Float32BufferAttribute(a, 3)),
            i.setIndex(o),
            i.computeVertexNormals(),
            new THREE.Mesh(
              i,
              new THREE.MeshPhongMaterial({
                color: 4165572,
                shininess: 80,
                side: THREE.DoubleSide,
                polygonOffset: !0,
                polygonOffsetFactor: -3,
                polygonOffsetUnits: -3,
              }),
            )
          );
        };
        if ("UT" === a) {
          const t = [];
          for (let e = 0; e <= 120; e++) {
            const n = e / 120;
            t.push([(N(n) - 0.5) * h, (n - 0.5) * d]);
          }
          q.add(Q(t, 0.045, 0.012));
        }
        if ("AM" === a) {
          const t = [];
          for (let e = 0; e <= 160; e++) {
            const n = e / 160;
            t.push([(n - 0.5) * h, (X(n) - 0.5) * d]);
          }
          q.add(Q(t, 0.1, 0.01));
        }
        if ("UT" === a) {
          const t = [];
          for (let e = 0; e <= 120; e++) {
            const n = e / 120;
            t.push([(N(n) - 0.5 + 0.035) * h, (n - 0.5) * d]);
          }
          const e = Q(t, 0.018, 0.02);
          ((e.material = new THREE.MeshLambertMaterial({
            color: 12036237,
            polygonOffset: !0,
            polygonOffsetFactor: -4,
            polygonOffsetUnits: -4,
            side: THREE.DoubleSide,
          })),
            q.add(e));
        }
        {
          const t = [],
            e = 0.05,
            n = (t, n) =>
              (Math.abs(t[0] - r[0]) < e && Math.abs(n[0] - r[0]) < e) ||
              (Math.abs(t[0] - r[0] - r[2]) < e && Math.abs(n[0] - r[0] - r[2]) < e) ||
              (Math.abs(t[1] - r[1]) < e && Math.abs(n[1] - r[1]) < e) ||
              (Math.abs(t[1] - r[1] - r[3]) < e && Math.abs(n[1] - r[1] - r[3]) < e);
          (function (t) {
            const e = [];
            let n,
              a = null;
            const o = /([MLZ])([^MLZ]*)/g;
            for (; (n = o.exec(t));) {
              if ("Z" === n[1]) {
                a && a.length && a.push(a[0]);
                continue;
              }
              const t = n[2].trim().split(/[ ,]+/).map(Number);
              ("M" === n[1] && ((a = []), e.push(a)), a && a.push([t[0], t[1]]));
            }
            return e;
          })(REGD[a]).forEach((e) => {
            for (let a = 0; a < e.length - 1; a++) {
              const o = e[a],
                i = e[a + 1];
              if (n(o, i)) continue;
              const s = ((o[0] - r[0]) / r[2]) * h - 5,
                l = ((o[1] - r[1]) / r[3]) * d - d / 2,
                c = ((i[0] - r[0]) / r[2]) * h - 5,
                p = ((i[1] - r[1]) / r[3]) * d - d / 2;
              t.push(s, D(s, l) + 0.035, l, c, D(c, p) + 0.035, p);
            }
          });
          const o = new THREE.BufferGeometry();
          (o.setAttribute("position", new THREE.Float32BufferAttribute(t, 3)),
            q.add(
              new THREE.LineSegments(
                o,
                new THREE.LineBasicMaterial({ color: 9306044, transparent: !0, opacity: 0.9 }),
              ),
            ));
        }
        const _ = (t, e, n, a, o) => {
            const i = new THREE.InstancedMesh(e, new THREE.MeshLambertMaterial({}), t),
              r = new THREE.Object3D(),
              l = new THREE.Color();
            let c = 0;
            for (let e = 0; e < 8 * t && c < t; e++) {
              const t = Math.random(),
                e = Math.random(),
                E = (t - 0.5) * h,
                u = (e - 0.5) * d,
                m = 181 * Math.round(e * M) + Math.round(t * p),
                f = k[m];
              if (!a(t, e, f / s, F[m] / s, G[m], A[m], E, u)) continue;
              let g = !1;
              for (const t of j)
                if (t.r && Math.hypot(E - t.x, u - t.z) < t.r) {
                  g = !0;
                  break;
                }
              if (g) continue;
              const y = o * (0.7 + 0.7 * Math.random());
              (r.position.set(E, f, u),
                (r.rotation.y = 6.28 * Math.random()),
                r.scale.set(y, y * (0.9 + 0.5 * Math.random()), y),
                r.updateMatrix(),
                i.setMatrixAt(c, r.matrix));
              const w = n[Math.floor(Math.random() * n.length)];
              (l.setRGB(w[0] / 255, w[1] / 255, w[2] / 255),
                l.offsetHSL(0, 0, 0.06 * (Math.random() - 0.5)),
                i.setColorAt(c, l),
                c++);
            }
            ((i.count = c),
              (i.instanceMatrix.needsUpdate = !0),
              i.instanceColor && (i.instanceColor.needsUpdate = !0),
              q.add(i));
          },
          J = new THREE.ConeGeometry(0.07, 0.32, 6);
        J.translate(0, 0.16, 0);
        const K = new THREE.IcosahedronGeometry(0.1, 1);
        (K.scale(1, 1.15, 1), K.translate(0, 0.12, 0));
        const tt = new THREE.IcosahedronGeometry(0.11, 1);
        (tt.scale(1.3, 0.6, 1.3),
          tt.translate(0, 0.16, 0),
          "UT" === a &&
            _(
              3200,
              J,
              [
                [30, 74, 46],
                [38, 84, 52],
                [24, 64, 40],
              ],
              (t, e, n, a) => n < 0.62 && a < 1.1 && n > 0.1,
            ),
          "NL" === a &&
            _(
              900,
              K,
              [
                [60, 110, 56],
                [74, 124, 60],
              ],
              (t, e, n, a, o, i) =>
                o > 0.62 &&
                ((30 * t) % 1 < 0.08 || ((30 * e) / 1) % 1 < 0.05 || Math.random() < 0.01) &&
                i < 0.5,
            ),
          "AM" === a &&
            _(
              5e3,
              K,
              [
                [26, 78, 40],
                [34, 92, 48],
                [20, 64, 34],
              ],
              (t, e, n, a, o, i) => a < 1.6 && i < 0.7,
            ),
          "ID" === a &&
            _(
              3200,
              K,
              [
                [34, 86, 48],
                [22, 72, 56],
                [30, 92, 60],
              ],
              (t, e, n, a, o) => o > 0.42 && a < 1.4,
            ),
          "EA" === a &&
            _(
              1500,
              tt,
              [
                [94, 98, 58],
                [110, 108, 60],
                [78, 90, 50],
              ],
              (t, e, n, a, o, i) => n > L / s + 0.02 && a < 0.9 && Math.random() < 0.5 + 0.5 * i,
            ));
        const et = [],
          nt = [],
          at = (t) => {
            const e = P(t.lon, t.lat),
              n = Math.max(0.03, Math.min(0.97, (e[0] - r[0]) / r[2])),
              a = Math.max(0.03, Math.min(0.97, (e[1] - r[1]) / r[3])),
              o = (n - 0.5) * h,
              i = (a - 0.5) * d;
            return [o, D(o, i), i];
          },
          ot = (t, e, n) =>
            new THREE.Mesh(
              new THREE.RingGeometry(0.88 * t, t, 48),
              new THREE.MeshBasicMaterial({
                color: e,
                transparent: !0,
                opacity: n,
                side: THREE.DoubleSide,
                depthWrite: !1,
                depthTest: !1,
              }),
            ),
          it = (t, e, n) => {
            n.userData = { it: t, kind: e };
            const a = new THREE.Mesh(
              new THREE.SphereGeometry(0.28, 8, 6),
              new THREE.MeshBasicMaterial({ transparent: !0, opacity: 0, depthWrite: !1 }),
            );
            ((a.position.y = 0.25), (a.userData.m = n), n.add(a));
            (new THREE.Group().add(n),
              q.add(n),
              et.push({ it: t, kind: e, grp: n, hit: a, ph: 6 * Math.random() }));
          };
        return (
          thin(
            AL.filter((t) => t.rk === a && inVB(t, a)),
            a,
          ).forEach((t) => {
            const e = "Unresolved" === t.status ? f : m,
              [n, a, o] = at(t),
              i = new THREE.Group(),
              s = 0.28 + 0.03 * Math.sqrt(t.ha),
              r = 0.1 + 0.016 * Math.sqrt(t.ha);
            i.position.set(n, a, o);
            const l = new THREE.Mesh(
              new THREE.CylinderGeometry(0.022, 0.038, s, 10),
              new THREE.MeshBasicMaterial({ color: e, transparent: !0, opacity: 0.85 }),
            );
            ((l.position.y = s / 2), i.add(l));
            const c = new THREE.Sprite(
              new THREE.SpriteMaterial({
                map: u(),
                color: e,
                transparent: !0,
                depthWrite: !1,
                blending: THREE.AdditiveBlending,
              }),
            );
            (c.scale.setScalar(0.5), (c.position.y = s), i.add(c));
            const h = ot(r, e, 0.9);
            if (
              ((h.rotation.x = -Math.PI / 2),
              (h.position.y = 0.03),
              i.add(h),
              (i.userData.ring = h),
              (i.userData.r = r),
              it(t, "al", i),
              /Fire/.test(t.cat))
            ) {
              const t = 90,
                e = new Float32Array(3 * t),
                i = [];
              for (let e = 0; e < t; e++)
                i.push({ a: 6.28 * Math.random(), r: Math.random() * r * 0.8, t: Math.random() });
              const s = new THREE.BufferGeometry();
              s.setAttribute("position", new THREE.BufferAttribute(e, 3));
              const l = new THREE.Points(
                s,
                new THREE.PointsMaterial({
                  map: u(),
                  color: 16742954,
                  size: 0.16,
                  transparent: !0,
                  depthWrite: !1,
                  blending: THREE.AdditiveBlending,
                }),
              );
              (l.position.set(n, a, o), q.add(l), nt.push({ m: l, fs: i, r: r }));
            }
            if (/Flood|Wetland/.test(t.cat)) {
              const t = new THREE.Mesh(
                new THREE.CircleGeometry(2.2 * r, 40),
                new THREE.MeshBasicMaterial({
                  color: 4169688,
                  transparent: !0,
                  opacity: 0.35,
                  depthWrite: !1,
                  depthTest: !1,
                }),
              );
              ((t.rotation.x = -Math.PI / 2), t.position.set(n, a + 0.02, o), q.add(t));
            }
          }),
          RE.filter((t) => t.rk === a).forEach((t) => {
            const [e, n, a] = at(t),
              o = new THREE.Group(),
              i = 0.12 + 0.012 * Math.sqrt(t.ha);
            o.position.set(e, n, a);
            const s = ot(i, g, 0.95);
            ((s.rotation.x = -Math.PI / 2), (s.position.y = 0.03), o.add(s));
            const r = new THREE.Mesh(
              new THREE.CircleGeometry(i, 32),
              new THREE.MeshBasicMaterial({
                color: 6274943,
                transparent: !0,
                opacity: 0.2,
                depthWrite: !1,
                depthTest: !1,
              }),
            );
            ((r.rotation.x = -Math.PI / 2), (r.position.y = 0.03), o.add(r));
            for (let t = 0; t < 5; t++) {
              const e = new THREE.Mesh(J, new THREE.MeshLambertMaterial({ color: 8116367 }));
              e.scale.setScalar(0.8);
              const n = (t / 5) * 6.28;
              (e.position.set(Math.cos(n) * i * 0.55, 0, Math.sin(n) * i * 0.55), o.add(e));
            }
            it(t, "re", o);
          }),
          HI.filter((t) => t.rk === a).forEach((t) => {
            const [e, n, a] = at(t),
              o = new THREE.Group();
            o.position.set(e, n, a);
            const i = new THREE.Mesh(
              new THREE.OctahedronGeometry(0.1),
              new THREE.MeshLambertMaterial({ color: 14248539, emissive: 4855824 }),
            );
            ((i.position.y = 0.5), o.add(i), (o.userData.spin = i));
            const s = new THREE.Mesh(
              new THREE.CylinderGeometry(0.006, 0.006, 0.5, 6),
              new THREE.MeshBasicMaterial({ color: 14248539 }),
            );
            ((s.position.y = 0.25), o.add(s), it(t, "hu", o));
          }),
          thin(
            BI.filter((t) => t.rk === a && inVB(t, a)),
            a,
          ).forEach((t) => {
            const [e, n, a] = at(t),
              o = new THREE.Group();
            o.position.set(e, n, a);
            const i = new THREE.Mesh(
              new THREE.SphereGeometry(0.05, 12, 10),
              new THREE.MeshBasicMaterial({ color: 6002116 }),
            );
            ((i.position.y = 0.16), o.add(i));
            const s = new THREE.Sprite(
              new THREE.SpriteMaterial({
                map: u(),
                color: 6002116,
                transparent: !0,
                depthWrite: !1,
                blending: THREE.AdditiveBlending,
              }),
            );
            (s.scale.setScalar(0.3), (s.position.y = 0.16), o.add(s), it(t, "bi", o));
          }),
          {
            g: q,
            mk: et,
            fire: nt,
            water: Y,
            hAt: D,
            Wd: h,
            Dp: d,
            k: a,
            dispose() {
              q.traverse((t) => {
                (t.geometry && t.geometry.dispose(),
                  t.material &&
                    (Array.isArray(t.material) ? t.material : [t.material]).forEach((t) => t.dispose()));
              });
            },
          }
        );
      }
      function Z(t, e, n) {
        return [t[0] + (e[0] - t[0]) * n, t[1] + (e[1] - t[1]) * n, t[2] + (e[2] - t[2]) * n];
      }
      const Q = $("#gfade"),
        _ = $("#gtip"),
        J = $("#ghud"),
        K = $("#gpanel"),
        tt = $("#gctl"),
        et = { al: "Alert", re: "Restoration", hu: "Human impact", bi: "Biodiversity" };
      function nt() {
        if (
          (r.setAttribute("aria-label", "globe" === v.mode ? "3D globe" : `3D terrain: ${R[v.reg][1]}`),
          "globe" === v.mode)
        )
          return void (J.innerHTML =
            "<b>Pilot regions</b> are outlined in green. Tap a region label, a marker, or zoom in to enter the 3D terrain.<br><span>Boundaries and coastlines: Natural Earth. " +
            (mode === "live"
              ? "Markers are live satellite detections: indicators, not proof."
              : "Marker positions are illustrative demo data.") +
            "</span>");
        const t = v.reg,
          e = AL.filter((e) => e.rk === t),
          n = HAN(e);
        J.innerHTML = `<b>${R[t][1]}</b> · ${R[t][0]} · ${R[t][4] || ""}<br>${e.length} alerts${e.length > 80 ? " (one marker per area cell)" : ""} · ${n} ha flagged<br><span>Relief is procedural, not real elevation. Coastlines and borders are real. Drag to orbit, scroll or pinch to zoom, tap markers.</span>`;
      }
      /* Terrain records list: the keyboard and screen-reader path to the 3D markers (#4). One Tab stop; the
         arrow keys, Home and End move between records. Focusing a record centres the terrain on its marker
         (when it has one: thinned live markers may not) and shows its tooltip; Enter opens the record. Items
         follow the layer chips. At <= 700 px the list is visually hidden until keyboard focus enters it. */
      const GPK = { alert: "al", restoration: "re", human: "hu", bio: "bi" },
        GPC = { re: "var(--gr)", hu: "var(--rd)", bi: "var(--bl)" };
      function at() {
        if ("terrain" !== v.mode) return ((K.hidden = !0), (K.innerHTML = ""), void gpShow(null));
        const t = v.reg,
          e = [...AL, ...RE, ...HI, ...BI].filter((e) => e.rk === t);
        ((v.fm = null),
          (K.hidden = !1),
          K.setAttribute("role", "region"),
          K.setAttribute("aria-labelledby", "gp-h"),
          K.setAttribute("aria-describedby", "gp-k"),
          (K.innerHTML =
            `<h2 id="gp-h">${esc(R[t][1])}: records</h2><p class="sr" id="gp-k">Up and down arrow keys move between records and show each one on the terrain. Enter opens the record.</p><ul>` +
            e
              .map((t) => {
                const e = GPK[t.kind];
                return `<li data-k="${e}"><button data-id="${esc(t.id)}" tabindex="-1"><i style="background:${"al" === e ? ("Unresolved" === t.status ? "var(--rd)" : "var(--am)") : GPC[e]}"></i><span><b>${esc(t.id)}</b>${esc(t.type || t.name || t.species || "")}<span class="sr">, ${et[e]}</span></span></button></li>`;
              })
              .join("") +
            `</ul><p class="gp0" hidden>No records on the layers shown.</p>`),
          gpSync(),
          (K.onclick = (t) => {
            const e = t.target.closest("[data-id]");
            if (!e) return;
            const n = A && A.mk.find((t) => t.it.id === e.dataset.id);
            (n &&
              ((V.tx = n.grp.position.x),
              (V.tz = n.grp.position.z),
              (V.ty = n.grp.position.y),
              (V.dist = Math.min(V.dist, 6.5))),
              openD(e.dataset.id));
          }),
          (K.onkeydown = (t) => {
            const e = [...K.querySelectorAll("li:not([hidden]) button")],
              n = e.indexOf(document.activeElement),
              a = { ArrowDown: n + 1, ArrowUp: n - 1, Home: 0, End: e.length - 1 }[t.key];
            n < 0 || null == a || (t.preventDefault(), e[Math.max(0, Math.min(e.length - 1, a))].focus());
          }));
      }
      (K.addEventListener("focusin", (t) => {
        const e = t.target.closest("[data-id]");
        e && (gpRove(e), gpShow(e.dataset.id));
      }),
        K.addEventListener("focusout", (t) => {
          K.contains(t.relatedTarget) || gpShow(null);
        }));
      function gpRove(t) {
        (K.querySelectorAll("button[data-id]").forEach((t) => (t.tabIndex = -1)), t && (t.tabIndex = 0));
      }
      function gpSync() {
        const t = [...K.querySelectorAll("li[data-k]")];
        t.forEach((t) => (t.hidden = !v.L[t.dataset.k]));
        const e = t.filter((t) => !t.hidden).map((t) => t.firstChild),
          n = K.querySelector(".gp0");
        (n && (n.hidden = e.length > 0),
          e.some((t) => 0 === t.tabIndex) || gpRove(e[0]),
          v.fm && !v.L[v.fm.kind] && gpShow(null));
      }
      function gpShow(t) {
        const e = t && A && A.mk.find((e) => e.it.id === t && v.L[e.kind]);
        if (((v.fm = e || null), !e)) return void (_.style.display = "none");
        ((V.tx = e.grp.position.x),
          (V.tz = e.grp.position.z),
          (V.ty = e.grp.position.y),
          (V.dist = Math.min(V.dist, 6.5)),
          yt(0, 0, e.it, e.kind));
      }
      function ot() {
        (document
          .querySelectorAll("#gregs .gchip")
          .forEach((t) => t.classList.toggle("on", t.dataset.k === v.reg)),
          (tt.hidden = "terrain" !== v.mode));
      }
      function it(t, e, n) {
        ((v.fly = {
          y: -Math.PI / 2 - (e * Math.PI) / 180,
          p: Math.max(-1.25, Math.min(1.25, (t * Math.PI) / 180)),
        }),
          (v.distT = n),
          (v.vy = v.vp = 0));
      }
      function st(t, e) {
        if (v.busy) return;
        ((v.busy = !0), (v.spin = !1), rt("spin", !1));
        const n = () => {
          (Q.classList.add("on"),
            L(() => {
              k &&
                (A && (U.remove(A.g), A.dispose()),
                (b.textContent = "Sculpting terrain…"),
                (b.style.display = "flex"),
                L(() => {
                  k &&
                    ((A = Y(t, v.ex)),
                    U.add(A.g),
                    (v.reg = t),
                    (v.mode = "terrain"),
                    (V.az = 0.5),
                    (V.pol = 1),
                    (V.dist = 13.5),
                    (V.tx = 0),
                    (V.tz = 0),
                    (V.ty = 0.25),
                    (V.auto = !RM()),
                    (_.style.display = "none"),
                    (b.style.display = "none"),
                    nt(),
                    at(),
                    ot(),
                    Q.classList.remove("on"),
                    (v.busy = !1));
                }, 40));
            }, 420));
        };
        if ("terrain" === v.mode || e) return void n();
        const a = R[t];
        (it(a[2], a[3], 1.5), L(n, 1500));
      }
      function rt(t, e) {
        const n = document.querySelector(`#glay [data-l="${t}"]`);
        n && (n.classList.toggle("on", !!e), n.setAttribute("aria-pressed", !!e));
      }
      const lt = {};
      let ct = 0,
        ht = 0,
        dt = 0,
        pt = 0,
        Et = 0;
      const Mt = () => {
        const t = Object.values(lt);
        return Math.hypot(t[0].x - t[1].x, t[0].y - t[1].y);
      };
      (r.addEventListener("pointerdown", (t) => {
        (r.setPointerCapture(t.pointerId),
          (lt[t.pointerId] = { x: t.clientX, y: t.clientY }),
          (v.drag = !0),
          (v.fly = null),
          (v.vy = v.vp = 0),
          (V.auto = !1),
          1 === Object.keys(lt).length &&
            ((ct = 0), (ht = performance.now()), (dt = t.clientX), (pt = t.clientY)),
          2 === Object.keys(lt).length && (Et = Mt()));
      }),
        r.addEventListener("pointermove", (t) => {
          if (!lt[t.pointerId])
            return void (function (t) {
              if ("terrain" !== v.mode || !A || "touch" === t.pointerType) return;
              gt(t.clientX, t.clientY);
              const e = mt.intersectObjects(
                A.mk.filter((t) => v.L[t.kind]).map((t) => t.hit),
                !1,
              );
              if (e.length) {
                const n = A.mk.find((t) => t.hit === e[0].object);
                (yt(t.clientX, t.clientY, n.it, n.kind), (r.style.cursor = "pointer"));
              } else ((_.style.display = "none"), (r.style.cursor = ""));
            })(t);
          if (((lt[t.pointerId] = { x: t.clientX, y: t.clientY }), 2 === Object.keys(lt).length)) {
            const t = Mt();
            if (Et > 0) {
              const e = Et / t;
              "globe" === v.mode
                ? (v.distT = v.dist = Math.max(1.3, Math.min(6, v.dist * e)))
                : (V.dist = Math.max(2.5, Math.min(20, V.dist * e)));
            }
            return ((Et = t), void (ct = 99));
          }
          const e = t.clientX - dt,
            n = t.clientY - pt;
          if (((dt = t.clientX), (pt = t.clientY), (ct += Math.abs(e) + Math.abs(n)), "globe" === v.mode)) {
            const t = (v.dist / 3.4) * 0.0055;
            ((v.vy = e * t),
              (v.vp = n * t),
              (v.yaw += v.vy),
              (v.pitch = Math.max(-1.3, Math.min(1.3, v.pitch + v.vp))));
          } else ((V.az -= 0.006 * e), (V.pol = Math.max(0.12, Math.min(1.45, V.pol - 0.005 * n))));
        }));
      const ut = (t) => {
        lt[t.pointerId] &&
          (delete lt[t.pointerId],
          Object.keys(lt).length ||
            ((v.drag = !1),
            ct < 7 &&
              performance.now() - ht < 500 &&
              (function (t, e) {
                if ((gt(t, e), "globe" === v.mode)) {
                  const n = mt.intersectObjects(
                      F.map((t) => t.hit),
                      !1,
                    ),
                    a = C.position.clone().normalize();
                  for (const o of n) {
                    const n = F.find((t) => t.hit === o.object);
                    if (
                      n &&
                      j[n.kind].visible &&
                      !(o.object.position.clone().normalize().applyQuaternion(I.quaternion).dot(a) < 0.2)
                    )
                      return (yt(t, e, n.it, n.kind), void openD(n.it.id));
                  }
                  return;
                }
                if (!A) return;
                const n = mt.intersectObjects(
                  A.mk.filter((t) => v.L[t.kind]).map((t) => t.hit),
                  !1,
                );
                if (n.length) {
                  const a = A.mk.find((t) => t.hit === n[0].object);
                  (yt(t, e, a.it, a.kind), openD(a.it.id));
                }
              })(t.clientX, t.clientY)),
          (Et = 0));
      };
      (r.addEventListener("pointerup", ut),
        r.addEventListener("pointercancel", ut),
        r.addEventListener(
          "wheel",
          (t) => {
            (t.preventDefault(), gZoom(1 + 0.09 * Math.sign(t.deltaY)));
          },
          { passive: !1 },
        ),
        r.addEventListener("keydown", gKey));
      /* Zoom by factor e (> 1 zooms out). Shared by the wheel and the + / - keys. On the globe, zooming in close
         to a pilot region enters its terrain, as with the mouse. */
      function gZoom(e) {
        if ("globe" === v.mode) {
          if (((v.distT = Math.max(1.3, Math.min(6, v.distT * e))), v.distT < 1.42 && !v.busy)) {
            const t = (function () {
              const t = C.position.clone().normalize();
              let e = null,
                n = 0.93;
              return (
                Object.keys(R).forEach((a) => {
                  const o = c(R[a][2], R[a][3], 1).applyQuaternion(I.quaternion).dot(t);
                  o > n && ((n = o), (e = a));
                }),
                e
              );
            })();
            t && st(t);
          }
        } else V.dist = Math.max(2.5, Math.min(20, V.dist * e));
      }
      /* Keyboard camera (#4): with the 3D view focused, the arrow keys orbit and + / - zoom, like dragging and
         scrolling. Keys with Ctrl, Alt or Meta are left to the browser (e.g. Ctrl + for page zoom). */
      function gKey(t) {
        if (t.ctrlKey || t.altKey || t.metaKey || v.busy) return;
        const e = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[t.key],
          n = { "+": 0.88, "=": 0.88, "-": 1.12, _: 1.12 }[t.key];
        if (!e && !n) return;
        if ((t.preventDefault(), n)) return void gZoom(n);
        if ("globe" === v.mode) {
          const t = (v.dist / 3.4) * 0.12;
          ((v.fly = null),
            (v.vy = v.vp = 0),
            (v.yaw += e[0] * t),
            (v.pitch = Math.max(-1.3, Math.min(1.3, v.pitch + e[1] * t))));
        } else
          ((V.auto = !1),
            (V.az -= 0.12 * e[0]),
            (V.pol = Math.max(0.12, Math.min(1.45, V.pol - 0.1 * e[1]))));
      }
      const mt = new THREE.Raycaster(),
        ft = new THREE.Vector2();
      function gt(t, e) {
        const n = r.getBoundingClientRect();
        (ft.set(((t - n.left) / n.width) * 2 - 1, (-(e - n.top) / n.height) * 2 + 1),
          mt.setFromCamera(ft, "globe" === v.mode ? C : W));
      }
      function yt(t, e, n, o) {
        const i = a.getBoundingClientRect();
        ((_.style.display = "block"),
          (_.style.left = t - i.left + "px"),
          (_.style.top = e - i.top + "px"),
          (_.innerHTML = `<b>${n.id}</b> ${et[o]}<br>${esc(n.type || n.name || n.species || "")}${n.ha ? " · " + n.ha + " ha" : ""}`));
      }
      (($("#gregs").onclick = (t) => {
        const e = t.target.closest("[data-k]");
        e && st(e.dataset.k);
      }),
        ($("#glbls").onclick = (t) => {
          const e = t.target.closest("[data-k]");
          e && st(e.dataset.k);
        }),
        ($("#glay").onclick = (t) => {
          const e = t.target.closest("[data-l]");
          if (!e) return;
          const n = e.dataset.l,
            a = !e.classList.contains("on");
          return (
            e.classList.toggle("on", a),
            e.setAttribute("aria-pressed", a),
            "spin" === n
              ? ((v.spin = a), void (V.auto = a))
              : "cl" === n
                ? ((v.L.cl = a ? 1 : 0), void (z && (z.visible = a)))
                : ((v.L[n] = a ? 1 : 0),
                  (j[n].visible = a),
                  A &&
                    A.mk.forEach((t) => {
                      t.kind === n && (t.grp.visible = a);
                    }),
                  void ("terrain" === v.mode && gpSync()))
          );
        }),
        ($("#gback").onclick = function () {
          v.busy ||
            "terrain" !== v.mode ||
            ((v.busy = !0),
            Q.classList.add("on"),
            L(() => {
              k &&
                ((v.mode = "globe"),
                (v.reg = null),
                A && (U.remove(A.g), A.dispose(), (A = null)),
                (v.dist = v.distT = 3.3),
                nt(),
                at(),
                ot(),
                (_.style.display = "none"),
                Q.classList.remove("on"),
                (v.busy = !1),
                (v.spin = !RM()),
                rt("spin", v.spin));
            }, 420));
        }),
        ($("#gex").onchange = (t) => {
          if (((v.ex = +t.target.value), "terrain" === v.mode && v.reg && !v.busy)) {
            const t = v.reg;
            ((v.mode = "globe"), st(t, !0));
          }
        }));
      const wt = window.ResizeObserver ? new ResizeObserver(() => bt()) : null;
      function bt() {
        const t = a.clientWidth,
          e = a.clientHeight;
        t &&
          e &&
          (H.setSize(t, e, !1),
          (C.aspect = W.aspect = t / e),
          (C.fov = t < e ? 60 : 42),
          C.updateProjectionMatrix(),
          W.updateProjectionMatrix());
      }
      (wt && wt.observe(a), addEventListener("resize", bt), bt());
      const Rt = [...document.querySelectorAll("#glbls .glb")],
        Tt = new THREE.Clock(),
        Ht = new THREE.Vector3();
      ((window._cl = () => {
        ((k = !1),
          cancelAnimationFrame(x),
          G.forEach(clearTimeout),
          removeEventListener("resize", bt),
          wt && wt.disconnect());
        try {
          (A && A.dispose(), H.dispose(), H.forceContextLoss());
        } catch (t) {}
      }),
        nt(),
        ot(),
        it(52.1, 5.3, 3.3),
        (v.yaw = v.fly.y),
        (v.pitch = 0.8),
        (v.dist = 3.6),
        (function t() {
          if (((x = requestAnimationFrame(t)), !k)) return;
          const e = Math.min(Tt.getDelta(), 0.05),
            n = Tt.elapsedTime;
          if ("globe" === v.mode) {
            if (v.fly && !v.drag) {
              const t = ((t) => {
                  for (; t > Math.PI;) t -= 6.283185;
                  for (; t < -Math.PI;) t += 6.283185;
                  return t;
                })(v.fly.y - v.yaw),
                n = v.fly.p - v.pitch,
                a = Math.min(1, 3 * e);
              ((v.yaw += t * a),
                (v.pitch += n * a),
                Math.abs(t) < 0.002 && Math.abs(n) < 0.002 && (v.fly = null));
            } else
              v.drag ||
                ((v.yaw += v.vy),
                (v.pitch = Math.max(-1.3, Math.min(1.3, v.pitch + v.vp))),
                (v.vy *= 0.94),
                (v.vp *= 0.94),
                v.spin && Math.abs(v.vy) < 5e-4 && (v.yaw += 0.07 * e));
            ((v.dist += (v.distT - v.dist) * Math.min(1, 3.5 * e)),
              I.rotation.set(v.pitch, v.yaw, 0),
              z && (z.rotation.y = 0.004 * n),
              C.position.set(0, 0, v.dist),
              C.lookAt(0, 0, 0),
              F.forEach((t) => {
                if (t.ring) {
                  const e = ((0.8 * n + t.ph) % 1.5) / 1.5,
                    a = 1 + 2.2 * e;
                  (t.ring.scale.set(a, a, 1), (t.ring.material.opacity = 0.7 * (1 - e)));
                }
              }),
              O.forEach((t) => {
                ((t.a += e * t.sp * 0.6), t.o.position.set(Math.cos(t.a) * t.r, 0, Math.sin(t.a) * t.r));
              }));
            const t = C.position.clone().normalize();
            (Rt.forEach((e) => {
              const n = e.dataset.k,
                o = c(R[n][2], R[n][3], 1.02).applyQuaternion(I.quaternion);
              Ht.copy(o).project(C);
              const i = o.clone().normalize().dot(t) > 0.25 && v.distT > 1.45;
              ((e.style.display = i ? "block" : "none"),
                i &&
                  ((e.style.left = ((Ht.x + 1) / 2) * a.clientWidth + "px"),
                  (e.style.top = ((1 - Ht.y) / 2) * a.clientHeight + "px")));
            }),
              H.render(B, C));
          } else if (A) {
            (Rt.forEach((t) => (t.style.display = "none")), V.auto && !v.drag && (V.az += 0.06 * e));
            const t = Math.sin(V.pol),
              a = V.tx + V.dist * t * Math.sin(V.az),
              o = V.ty + V.dist * Math.cos(V.pol),
              i = V.tz + V.dist * t * Math.cos(V.az);
            if ((W.position.set(a, o, i), W.lookAt(V.tx, V.ty, V.tz), v.fm)) {
              /* keep the focused record's tooltip on its marker while the camera moves */
              (W.updateMatrixWorld(), v.fm.grp.getWorldPosition(Ht), (Ht.y += 0.3), Ht.project(W));
              const t = Ht.z < 1 && Math.abs(Ht.x) < 1 && Math.abs(Ht.y) < 1;
              ((_.style.display = t ? "block" : "none"),
                t &&
                  ((_.style.left = ((Ht.x + 1) / 2) * r.clientWidth + "px"),
                  (_.style.top = ((1 - Ht.y) / 2) * r.clientHeight + "px")));
            }
            if (A.water) {
              const t = A.water.geometry.attributes.position,
                e = A.water.userData.base;
              for (let a = 0; a < t.count; a++) {
                const o = e[3 * a],
                  i = e[3 * a + 2];
                t.setY(a, 0.012 * Math.sin(2.1 * o + 1.3 * n) + 0.01 * Math.sin(2.7 * i + 1.7 * n));
              }
              ((t.needsUpdate = !0), A.water.geometry.computeVertexNormals());
            }
            (A.mk.forEach((t) => {
              const e = t.grp.userData;
              if (e.ring) {
                const a = ((0.7 * n + t.ph) % 1.6) / 1.6,
                  o = 1 + 0.45 * a;
                (e.ring.scale.set(o, o, 1), (e.ring.material.opacity = 0.9 * (1 - a)));
              }
              e.spin && ((e.spin.rotation.y = n), (e.spin.position.y = 0.5 + 0.04 * Math.sin(2 * n + t.ph)));
            }),
              A.fire.forEach((t) => {
                const n = t.m.geometry.attributes.position;
                (t.fs.forEach((t, a) => {
                  ((t.t = (t.t + 0.5 * e) % 1),
                    n.setXYZ(
                      a,
                      Math.cos(t.a) * t.r * (1 - 0.5 * t.t),
                      0.7 * t.t,
                      Math.sin(t.a) * t.r * (1 - 0.5 * t.t),
                    ));
                }),
                  (n.needsUpdate = !0));
              }),
              H.render(U, W));
          }
        })(),
        L(() => {
          try {
            const n = (function () {
              const n = 2048,
                a = 1024,
                i = 2e3,
                r = 1440,
                c = () => {
                  const t = document.createElement("canvas");
                  ((t.width = i), (t.height = r));
                  const e = t.getContext("2d");
                  return (e.scale(2, 2), (e.fillStyle = "#fff"), [t, e]);
                },
                [, E] = c(),
                [, u] = c();
              (E.fill(l()), Object.keys(REGD).forEach((t) => u.fill(new Path2D(REGD[t]))));
              const m = E.getImageData(0, 0, i, r).data,
                f = u.getImageData(0, 0, i, r).data,
                g = new Uint8ClampedArray(n * a * 4),
                y = new Uint8ClampedArray(n * a * 4),
                w = new Uint8ClampedArray(n * a * 4),
                b = [46, 104, 58],
                R = [94, 128, 70],
                T = [58, 88, 66],
                H = [142, 148, 134],
                v = [236, 242, 246],
                x = [192, 162, 106],
                k = [118, 104, 90],
                A = (t, n, a) => [e(t[0], n[0], a), e(t[1], n[1], a), e(t[2], n[2], a)];
              for (let s = 0; s < a; s++) {
                const r = 90 - ((s + 0.5) / a) * 180,
                  l = Math.max(-80, Math.min(82, r)),
                  c = Math.min(1439, Math.max(0, Math.floor(2 * P(0, l)[1]))),
                  E = Math.abs(r);
                for (let a = 0; a < n; a++) {
                  const l = ((a + 0.5) / n) * 360 - 180,
                    M = Math.min(1999, Math.floor(((a + 0.5) / n) * i)),
                    u = 4 * (c * i + M),
                    G = 4 * (s * n + a);
                  let L = m[u + 3] / 255;
                  const B = f[u + 3] / 255;
                  r < -63 && (L = 1);
                  let C,
                    I = 0,
                    P = 0;
                  if (r > 81.5 || r < -63) {
                    const t = o(0.4 * l, 0.4 * r, 3, 9);
                    ((C = [225 + 25 * t, 235 + 18 * t, 242]), (I = 70 + 60 * t), (P = 90));
                  } else if (L < 0.5) {
                    let t = 0;
                    const n = 6;
                    for (let e = -n; e <= n; e += n)
                      for (let a = -n; a <= n; a += n) {
                        if (!a && !e) continue;
                        const n = Math.min(1999, Math.max(0, M + a));
                        t += m[4 * (Math.min(1439, Math.max(0, c + e)) * i + n) + 3] > 127 ? 1 : 0;
                      }
                    t /= 8;
                    const a = Math.cos((r * Math.PI) / 180),
                      s = o(0.3 * l, 0.3 * r, 3, 4);
                    ((C = A(
                      [e(8, 14, a) + 6 * s, e(34, 76, a) + 10 * s, e(70, 128, a) + 10 * s],
                      [40, 138, 150],
                      Math.min(1, 1.4 * t),
                    )),
                      (P = 215),
                      (I = 0));
                  } else {
                    const e = Math.min(
                      1,
                      t(14, 24, E) * (1 - t(30, 42, E)) * (0.35 + 0.9 * o(0.15 * l, 0.15 * r, 3, 2)) +
                        p(d, l, r),
                    );
                    ((C = A(b, R, t(18, 38, E))),
                      (C = A(C, T, t(45, 58, E))),
                      (C = A(C, H, t(60, 70, E))),
                      (C = A(C, v, t(70, 80, E))),
                      (C = A(C, x, 0.85 * e)));
                    const n = p(h, l, r);
                    ((C = A(C, k, 0.7 * n)), (C = A(C, v, 0.85 * t(0.72, 1, n))));
                    const a = o(0.9 * l, 0.9 * r, 3, 2);
                    ((C = [C[0] * (0.88 + 0.24 * a), C[1] * (0.88 + 0.24 * a), C[2] * (0.88 + 0.24 * a)]),
                      (I = 60 + 150 * n + 40 * a),
                      (P = 14));
                  }
                  if (B > 0 && r > -63 && r < 81.5) {
                    let t = 0;
                    const e = 3;
                    for (const [n, a] of [
                      [e, 0],
                      [-e, 0],
                      [0, e],
                      [0, -e],
                    ]) {
                      const e = Math.min(1999, Math.max(0, M + n));
                      f[4 * (Math.min(1439, Math.max(0, c + a)) * i + e) + 3] < 128 && (t = 1);
                    }
                    ((C = A(C, [88, 224, 150], 0.3 * B)), t && B > 0.5 && (C = A(C, [190, 255, 215], 0.9)));
                  }
                  ((g[G] = C[0]),
                    (g[G + 1] = C[1]),
                    (g[G + 2] = C[2]),
                    (g[G + 3] = 255),
                    (y[G] = y[G + 1] = y[G + 2] = I),
                    (y[G + 3] = 255),
                    (w[G] = w[G + 1] = w[G + 2] = P),
                    (w[G + 3] = 255));
                }
              }
              const G = 1024,
                L = 512,
                B = new Uint8ClampedArray(2097152);
              for (let e = 0; e < L; e++) {
                const n = 90 - ((e + 0.5) / L) * 180,
                  a = Math.cos((n * Math.PI) / 180),
                  o = Math.sin((n * Math.PI) / 180);
                for (let i = 0; i < G; i++) {
                  const r = ((((i + 0.5) / G) * 360 - 180) * Math.PI) / 180,
                    l = Math.cos(r) * a * 2.2,
                    c = Math.sin(r) * a * 2.2,
                    h = 2.2 * o;
                  let d = 0,
                    p = 0.5,
                    E = 1,
                    M = 0;
                  for (let t = 0; t < 4; t++)
                    ((d += p * s(l * E + 13 * t, h * E, c * E)), (M += p), (E *= 2.1), (p *= 0.5));
                  d /= M;
                  const u = t(0.5, 0.72, d) * (0.55 + 0.45 * t(0, 0.35, 1 - Math.abs(n) / 90)),
                    m = 4 * (e * G + i);
                  ((B[m] = B[m + 1] = B[m + 2] = 255), (B[m + 3] = 210 * u));
                }
              }
              return { map: M(g, n, a), bump: M(y, n, a), spec: M(w, n, a), cloud: M(B, G, L) };
            })();
            ((D = new THREE.Mesh(
              new THREE.SphereGeometry(1, 128, 96),
              new THREE.MeshPhongMaterial({
                map: n.map,
                bumpMap: n.bump,
                bumpScale: 0.018,
                specularMap: n.spec,
                specular: 2109504,
                shininess: 12,
              }),
            )),
              I.add(D),
              (z = new THREE.Mesh(
                new THREE.SphereGeometry(1.014, 96, 64),
                new THREE.MeshPhongMaterial({ map: n.cloud, transparent: !0, depthWrite: !1 }),
              )),
              I.add(z),
              (function () {
                const t = (t, e, n, a, o, i) => {
                    (n.position.copy(o),
                      a.position.copy(o),
                      j[e].add(n, a),
                      i &&
                        (i.position.copy(o),
                        i.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), o.clone().normalize()),
                        j[e].add(i)),
                      F.push({ it: t, kind: e, hit: a, ring: i, ph: 6 * Math.random() }));
                  },
                  e = () =>
                    new THREE.Mesh(
                      new THREE.SphereGeometry(0.03, 8, 6),
                      new THREE.MeshBasicMaterial({ transparent: !0, opacity: 0, depthWrite: !1 }),
                    );
                (AL.forEach((n) => {
                  const a = "Unresolved" === n.status ? f : m,
                    o = c(n.lat, n.lon, 1.008),
                    i = 0.011 + 9e-4 * Math.sqrt(n.ha),
                    s = new THREE.Mesh(
                      new THREE.RingGeometry(1.6 * i, 2 * i, 32),
                      new THREE.MeshBasicMaterial({
                        color: a,
                        transparent: !0,
                        opacity: 0.7,
                        side: THREE.DoubleSide,
                        depthWrite: !1,
                      }),
                    );
                  t(
                    n,
                    "al",
                    new THREE.Mesh(
                      new THREE.SphereGeometry(i, 16, 12),
                      new THREE.MeshBasicMaterial({ color: a }),
                    ),
                    e(),
                    o,
                    s,
                  );
                }),
                  RE.forEach((n) => {
                    const a = c(n.lat, n.lon, 1.008),
                      o = new THREE.Mesh(
                        new THREE.TorusGeometry(0.016, 0.004, 8, 20),
                        new THREE.MeshBasicMaterial({ color: g }),
                      );
                    (o.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), a.clone().normalize()),
                      t(n, "re", o, e(), a));
                  }),
                  HI.forEach((n) =>
                    t(
                      n,
                      "hu",
                      new THREE.Mesh(
                        new THREE.OctahedronGeometry(0.014),
                        new THREE.MeshBasicMaterial({ color: y }),
                      ),
                      e(),
                      c(n.lat, n.lon, 1.012),
                    ),
                  ),
                  BI.forEach((n) =>
                    t(
                      n,
                      "bi",
                      new THREE.Mesh(
                        new THREE.SphereGeometry(0.007, 10, 8),
                        new THREE.MeshBasicMaterial({ color: w }),
                      ),
                      e(),
                      c(n.lat, n.lon, 1.006),
                    ),
                  ));
              })(),
              (b.style.display = "none"));
          } catch (t) {
            T("Could not build the globe texture: " + t.message);
          }
        }, 40));
    },
  };
})();
