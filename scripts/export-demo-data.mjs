// Extracts the demo data generated inline in frontend/index.html into
// backend/app/seed/demo_data.json, so the API serves exactly what the page shows.
// Usage: node scripts/export-demo-data.mjs
import { readFileSync, writeFileSync } from "node:fs";
import vm from "node:vm";

const html = readFileSync(new URL("../frontend/index.html", import.meta.url), "utf8");
const start = html.indexOf("<script>\nconst R=");
const end = html.indexOf("const WORLD=");
if (start < 0 || end < 0) throw new Error("Demo data block not found in frontend/index.html");
const code = html.slice(start + "<script>\n".length, end);

const ctx = {};
vm.runInNewContext(`${code};globalThis.out={R,ST,ECO,AL,RE,HI,BI,EV,SRC};`, ctx);
const { R, ST, ECO, AL, RE, HI, BI, EV, SRC } = ctx.out;
const data = {
  statuses: ST,
  regions: Object.entries(R).map(([key, [country, region, lat, lon, ecosystem]]) => ({
    key, country, region, lat, lon, ecosystem, ecosystems: ECO[key],
  })),
  alerts: AL, restoration: RE, human_activity: HI, biodiversity: BI, evidence: EV,
  sources: SRC.map(([name, url, provides, terms, state]) => ({ name, url, provides, terms, state })),
};
const out = new URL("../backend/app/seed/demo_data.json", import.meta.url);
writeFileSync(out, JSON.stringify(data, null, 1) + "\n");
console.log(Object.fromEntries(Object.entries(data).map(([k, v]) => [k, v.length])));
