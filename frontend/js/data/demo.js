const R = {
  UT: ["India", "Uttarakhand", 30.07, 79.02, "Himalayan forest"],
  NL: ["Netherlands", "Netherlands", 52.1, 5.3, "Wetland"],
  AM: ["Brazil", "Amazon", -3.4, -60, "Tropical forest"],
  ID: ["Indonesia", "Indonesia", -0.8, 113.9, "Mangrove / peatland"],
  EA: ["Kenya/Tanzania", "East Africa", -1.8, 36.8, "Savannah"],
};
const ST = ["Detected", "Corroborated", "Field verified", "Scientifically reviewed", "Unresolved"];
const j = (v, n, k) => +(v + (((n * 37 + k * 11) % 17) - 8) * 0.11).toFixed(3);
const ECO = {
  UT: ["Himalayan forest", "Mountain river"],
  NL: ["Wetland", "Agricultural landscape"],
  AM: ["Tropical forest", "Tropical forest"],
  ID: ["Mangrove", "Peatland"],
  EA: ["Savannah", "Grassland"],
};
const AL = [
  ["UT", "Forest-cover change", "Potential vegetation decline", 12.5, 0.78, "Sentinel-2"],
  ["UT", "Land-use change", "Slope disturbance near road corridor", 4.2, 0.66, "Sentinel-1"],
  ["NL", "Wetland change", "Water-level anomaly", 31, 0.71, "Sentinel-2"],
  ["NL", "Land-use change", "Possible agricultural intensification", 18, 0.6, "Landsat"],
  ["AM", "Forest-cover change", "Tree-cover loss alert", 240, 0.84, "GFW alerts"],
  ["AM", "Fire event", "Active fire cluster", 95, 0.9, "NASA FIRMS"],
  ["ID", "Mangrove change", "Mangrove extent reduction", 52, 0.73, "Global Mangrove Watch"],
  ["ID", "Fire event", "Peatland fire hotspot", 130, 0.88, "NASA FIRMS"],
  ["EA", "Vegetation trend", "Grassland browning", 410, 0.62, "Copernicus Land"],
  ["EA", "Flood event", "Seasonal flood extent", 260, 0.8, "Sentinel-1"],
].map((a, i) => {
  const r = R[a[0]];
  return {
    id: `EO-${a[0]}-${String((i % 2) + 1).padStart(3, "0")}`,
    rk: a[0],
    country: r[0],
    region: r[1],
    eco: ECO[a[0]][i % 2],
    cat: a[1],
    type: a[2],
    ha: a[3],
    conf: a[4],
    src: "Demo (simulated " + a[5] + "-style detection)",
    lat: j(r[2], i, 1),
    lon: j(r[3], i, 2),
    date: `2026-${String(5 + (i % 5)).padStart(2, "0")}-${String(3 + i * 2).padStart(2, "0")}`,
    status: ST[[0, 1, 0, 4, 2, 1, 0, 4, 0, 3][i]],
    kind: "alert",
  };
});
const RN = [
  "Native forest recovery",
  "Riparian buffer",
  "Wetland rewetting",
  "Hedgerow corridor",
  "Gap-planting & natural regeneration",
  "Fire-break rehabilitation",
  "Mangrove replanting",
  "Peat rewetting",
  "Rangeland enclosure",
  "Wildlife corridor",
];
const RS = ["UT", "UT", "NL", "NL", "AM", "AM", "ID", "ID", "EA", "EA"];
const RE = RS.map((k, i) => {
  const r = R[k];
  return {
    id: `REST-${k}-${String((i % 2) + 1).padStart(3, "0")}`,
    rk: k,
    name: RN[i],
    country: r[0],
    region: r[1],
    eco: ECO[k][i % 2],
    ha: [125, 40, 210, 15, 800, 60, 150, 500, 1200, 300][i],
    start: `${2022 + (i % 4)}-0${1 + (i % 9)}-01`,
    prog: [45, 70, 55, 80, 30, 50, 38, 25, 60, 20][i],
    field: [
      "Pending",
      "Done",
      "Partial",
      "Done",
      "Pending",
      "Partial",
      "Pending",
      "Pending",
      "Partial",
      "Pending",
    ][i],
    ndvi: [0.42, 0.51, 0.38, 0.45, 0.36, 0.4, 0.3, 0.34, 0.28, 0.31][i],
    lat: j(r[2], i, 3),
    lon: j(r[3], i, 4),
    kind: "restoration",
    obj: "Recover native vegetation structure (not tree counts alone)",
  };
});
const HN = [
  "Road widening",
  "Hydropower tunnel",
  "Dike reinforcement",
  "Residential expansion",
  "Logging concession",
  "Soy conversion",
  "Aquaculture ponds",
  "Palm oil estate",
  "Quarry",
  "Rail line",
];
const HI = RS.map((k, i) => {
  const r = R[k];
  return {
    id: `HUM-${k}-${String((i % 2) + 1).padStart(3, "0")}`,
    rk: k,
    name: HN[i],
    country: r[0],
    region: r[1],
    eco: ECO[k][i % 2],
    lat: j(r[2], i, 5),
    lon: j(r[3], i, 6),
    ref: `DEMO-REF-${100 + i}`,
    alerts: AL.filter((a) => a.rk === k)
      .map((a) => a.id)
      .slice(0, 1 + (i % 2)),
    oblig: i % 3 ? "Compensatory restoration under review" : "None recorded",
    open: "Is the spatial overlap causal? Boundary and approval date unverified.",
    kind: "human",
  };
});
const SP = [
  ["Himalayan monal", "LC"],
  ["Snow leopard", "VU"],
  ["Eurasian spoonbill", "LC"],
  ["Black-tailed godwit", "NT"],
  ["Jaguar", "NT"],
  ["Giant otter", "EN"],
  ["Proboscis monkey", "EN"],
  ["Orangutan (Bornean)", "CR"],
  ["African elephant", "EN"],
  ["Lion", "VU"],
];
const BI = Array.from({ length: 20 }, (_, i) => {
  const k = Object.keys(R)[Math.floor(i / 4)],
    r = R[k],
    s = SP[Math.floor(i / 2)];
  return {
    id: `BIO-${k}-${String((i % 4) + 1).padStart(3, "0")}`,
    rk: k,
    country: r[0],
    region: r[1],
    eco: ECO[k][i % 2],
    species: s[0],
    iucn: s[1],
    basis: ["Observed", "Predicted to occur", "Habitat model estimate", "Field verified"][i % 4],
    lat: j(r[2], i, 7),
    lon: j(r[3], i, 8),
    date: `2026-0${1 + (i % 9)}-1${i % 9}`,
    invasive: i % 7 === 6,
    kind: "bio",
  };
});
const EV = [];
AL.forEach((a, i) => {
  ["Satellite detection", "Documentary record", "Field / review note"].forEach((c, n) =>
    EV.push({
      id: `EVD-${String(i * 3 + n + 1).padStart(3, "0")}`,
      cat: c,
      link: a.id,
      rk: a.rk,
      country: a.country,
      region: a.region,
      eco: a.eco,
      org: ["Copernicus (demo)", "Public registry (demo)", "Partner NGO (demo)"][n],
      url: [
        "https://dataspace.copernicus.eu/",
        "https://parivesh.nic.in/",
        "https://www.globalforestwatch.org/",
      ][n],
      obs: a.date,
      proc: "2026-10-30",
      method: ["Index differencing", "Document linkage", "Ranger/field protocol"][n],
      conf: +(a.conf - n * 0.05).toFixed(2),
      status: ST[(i + n * 2) % 5],
      reviewer: n == 2 ? "Pending" : "Analyst A (demo)",
      notes: "Illustrative record. Indicator only.",
      ver: "v1 (2026-10-30)",
      kind: "evidence",
    }),
  );
});
[AL, RE, HI, BI, EV].forEach((a) => a.forEach((x) => (x.source = "Illustrative demo dataset")));
const ALL = [...AL, ...RE, ...HI, ...BI, ...EV];
const SRC = [
  [
    "Copernicus Data Space",
    "https://dataspace.copernicus.eu/",
    "Sentinel-1/2 imagery",
    "Free; Copernicus terms; account/API key",
    "Not connected",
  ],
  [
    "Global Forest Watch",
    "https://www.globalforestwatch.org/help/developers/",
    "Tree-cover loss and alerts",
    "Varies by dataset (CC BY 4.0 for many); API key required; check commercial terms",
    "Not connected",
  ],
  [
    "NASA FIRMS",
    "https://firms.modaps.eosdis.nasa.gov/api/",
    "Active fire detections",
    "Open; MAP_KEY required",
    "Not connected",
  ],
  [
    "GBIF",
    "https://api.gbif.org/v1/",
    "Species occurrences",
    "Per-record CC0/CC BY/CC BY-NC; check each",
    "Not connected",
  ],
  [
    "IUCN Red List",
    "https://www.iucnredlist.org/",
    "Threat status",
    "Terms restrict commercial use; token required",
    "Not connected",
  ],
  [
    "Global Mangrove Watch",
    "https://www.globalmangrovewatch.org/",
    "Mangrove extent",
    "Check dataset licence",
    "Not connected",
  ],
  ["Ramsar RSIS", "https://rsis.ramsar.org/", "Wetland sites", "Check terms", "Not connected"],
  [
    "PDOK / Nationaal Georegister",
    "https://www.pdok.nl/",
    "Dutch boundaries, land use",
    "Mostly CC0 / CC BY",
    "Not connected",
  ],
  [
    "PARIVESH / FSI / CAMPA",
    "https://parivesh.nic.in/",
    "India clearances, forest cover, CAMPA",
    "Check terms; do not scrape",
    "Not connected",
  ],
  [
    "USGS Landsat / NASA Earthdata",
    "https://www.usgs.gov/landsat-missions",
    "Historical imagery",
    "Public domain / free; login for some",
    "Not connected",
  ],
  ["ESA/EEA/CDS/FAO", "https://www.eea.europa.eu/", "Context datasets", "Per dataset", "Not connected"],
];
