import { boundsFor, cameraPage, cameraMatches, formatWhen, groupCameras, imageUrl } from "./model.mjs?v=20261207c";

const queryInput = document.querySelector("#query");
const presets = document.querySelector("#presets");
const inlineOnly = document.querySelector("#inline-only");
const finding = document.querySelector("#finding");
const map = document.querySelector("#map");
const frames = document.querySelector("#frames");
const more = document.querySelector("#more");
const areas = document.querySelector("#areas");
const state = { cameras: [], sources: {}, area: "", shown: 12, limit: 12, pending: [] };

function clear(node) {
  node.replaceChildren();
}

function remember() {
  try {
    localStorage.setItem("coolcode:highwayframe:query", queryInput.value);
    localStorage.setItem("coolcode:highwayframe:area", state.area);
  } catch { /* private mode */ }
}

function recall(key) {
  try { return localStorage.getItem("coolcode:highwayframe:" + key); } catch { return null; }
}

function matches() {
  const matching = state.cameras.filter(camera =>
    (!state.area || state.area === camera.area) && cameraMatches(camera, queryInput.value));
  const inline = matching.filter(camera => imageUrl(camera));
  const outside = matching.length - inline.length;
  const counts = document.querySelector("#display-count");
  counts.textContent = inline.length.toLocaleString("en-CA")+" views here · "+
    outside.toLocaleString("en-CA")+" at the source"+(inlineOnly.checked && outside ? " (hidden)" : "");
  return groupCameras(inlineOnly.checked ? inline : matching);
}

function cameraFeatures(groups) {
  return {
    type: "FeatureCollection",
    features: groups.filter((group) => Number.isFinite(group.lat) && Number.isFinite(group.lon)).map((group) => ({
      type: "Feature",
      properties: { id: group.id },
      geometry: { type: "Point", coordinates: [group.lon, group.lat] },
    })),
  };
}

function showPopup(streets, coordinates, content) {
  state.popup?.remove();
  // Leave room above the selected point even at the edge of a phone screen.
  streets.easeTo({ center: coordinates, offset: [0, map.clientHeight / 2 - 34], duration: 0 });
  const maxWidth = `${Math.min(280, map.clientWidth - 24)}px`;
  state.popup = new window.maplibregl.Popup({ anchor: "bottom", offset: 9, maxWidth })
    .setLngLat(coordinates)
    .setDOMContent(content)
    .addTo(streets);
}

function paintMap() {
  state.popup?.remove();
  if (!state.map || !state.mapReady) return;
  state.map.getSource("cameras").setData(cameraFeatures(state.pending));
  state.map.resize();
  const bounds = boundsFor(state.pending);
  if (!bounds || map.hidden) return;
  state.map.fitBounds([[bounds.minLon, bounds.minLat], [bounds.maxLon, bounds.maxLat]], { padding: 40, animate: false, maxZoom: 13 });
}

function ensureMap() {
  if (state.map || state.mapFailed) return;
  if (!window.maplibregl) {
    state.mapFailed = true;
    map.textContent = "The street map did not load.";
    return;
  }
  try {
    const streets = new window.maplibregl.Map({
      container: map,
      style: state.config.mapStyle || "https://tiles.openfreemap.org/styles/positron",
      center: [-122.6, 49.1],
      zoom: 10,
      scrollZoom: false,
      cooperativeGestures: false,
      attributionControl: true,
    });
    streets.addControl(new window.maplibregl.NavigationControl({ showCompass: false }), "top-right");
    streets.on("load", () => {
      streets.addSource("cameras", { type: "geojson", data: cameraFeatures([]) });
      streets.addLayer({
        id: "cameras",
        type: "circle",
        source: "cameras",
        paint: {
          "circle-radius": 7,
          "circle-color": "#1f4f6b",
          "circle-stroke-width": 1.5,
          "circle-stroke-color": "#faf9ed",
        },
      });
      streets.on("click", "cameras", (event) => {
        const feature = event.features && event.features[0];
        if (!feature) return;
        const index = state.pending.findIndex((group) => group.id === feature.properties.id);
        if (index < 0) return;
        const group = state.pending[index];
        const panel = document.createElement("div");
        const name = document.createElement("strong");
        name.textContent = siteTitle(group);
        if (group.views.length === 1 && !imageUrl(group.views[0]) && cameraPage(group.views[0])) {
          const link = anchor(cameraPage(group.views[0]), "Open at "+state.sources[group.area].credit+" ↗");
          link.className = "source-view";
          panel.append(name, group.region || "", link);
          showPopup(streets, feature.geometry.coordinates, panel);
          return;
        }
        const open = document.createElement("button");
        open.type = "button";
        open.className = "open-camera";
        open.textContent = group.views.length === 1 ? "View camera" : `View ${group.views.length} cameras`;
        open.addEventListener("click", () => {
          // A distant pin should never require rendering hundreds of earlier cards.
          if (!Array.from(frames.children).some(card => card.dataset.site === group.id)) {
            state.pinned = group.id;
            drawFrames(state.pending);
          }
          const card = Array.from(frames.children).find(card => card.dataset.site === group.id);
          card.focus({ preventScroll: true });
          card.scrollIntoView({ block: "start" });
        });
        panel.append(name, group.region || "", open);
        showPopup(streets, feature.geometry.coordinates, panel);
      });
      streets.on("mouseenter", "cameras", () => { streets.getCanvas().style.cursor = "pointer"; });
      streets.on("mouseleave", "cameras", () => { streets.getCanvas().style.cursor = ""; });
      state.mapReady = true;
      paintMap();
    });
    state.map = streets;
  } catch {
    state.mapFailed = true;
    map.textContent = "The street map did not start in this browser.";
  }
}

function drawMap(groups) {
  state.pending = groups;
  const placed = groups.filter(group => Number.isFinite(group.lat) && Number.isFinite(group.lon)).length;
  map.hidden = !placed;
  const missing = groups.length - placed;
  document.querySelector("#map-note").textContent = [
    placed && "Select a dot to jump to a camera site.",
    missing && (state.area === "ns" ? "Nova Scotia publishes place names without coordinates here. Browse the pictures below." :
      missing.toLocaleString("en-CA")+" sites without coordinates appear only in the list."),
  ].filter(Boolean).join(" ");
  if (placed) ensureMap();
  paintMap();
}

function siteTitle(group) {
  return group.highway ? `Highway ${group.highway} · ${group.name}` : group.name;
}

function drawFrames(groups, reload=false) {
  clear(frames);
  const shown = groups.slice(0, state.shown);
  const pinned = groups.find(group => group.id === state.pinned);
  if (pinned && !shown.includes(pinned)) shown.unshift(pinned);
  for (const group of shown) {
    const source = state.sources[group.area];
    const card = document.createElement("article");
    card.className = "site";
    card.dataset.site = group.id;
    const heading = document.createElement("h3");
    heading.textContent = siteTitle(group);
    card.tabIndex = -1;
    card.setAttribute("aria-label", heading.textContent);
    const meta = document.createElement("p");
    meta.textContent = [source.label, group.region, group.views.length > 1 ? group.views.length+" views" : ""].filter(Boolean).join(" · ");
    const views = document.createElement("div");
    views.className = "views";
    for (const camera of group.views) {
      const figure = document.createElement("figure");
      const src = imageUrl(camera);
      const page = cameraPage(camera) || source.source;
      if (!src && cameraPage(camera)) {
        const n = group.views.length > 1 ? " "+(views.childElementCount+1) : "";
        const suffix = camera.orientation?.split("_").pop();
        const direction = {quadN:"North",quadS:"South",quadE:"East",quadW:"West",pano:"Panorama"}[suffix];
        const label = camera.unavailable ? "Out of order at last check · Open camera page" : group.area === "surrey" ? "Open still"+n+(direction ? " · "+direction : "") : "Open camera page";
        const link = anchor(page, label+" · "+source.credit+" ↗");
        link.className = "source-view";
        link.setAttribute("aria-label", label+" · "+source.credit+" · "+group.name);
        views.append(link);
        continue;
      }
      const caption = document.createElement("figcaption");
      caption.textContent = [camera.caption,source.credit].filter(Boolean).join(" · ")+" · ";
      caption.append(anchor(page, page === src ? "Open still" : "Camera page"));
      const miss = document.createElement("p");
      miss.className = "miss";
      miss.textContent = "This picture is unavailable. Check the operator’s source below.";
      if (src) {
        const image = document.createElement("img");
        image.alt = "Open "+(camera.caption || camera.name)+" camera";
        image.loading = "lazy";
        image.decoding = "async";
        const link = anchor(page, "");
        image.addEventListener("error", () => link.replaceWith(miss));
        image.src = reload ? src+"?refresh="+Date.now() : src;
        link.append(image);
        figure.append(link);
      } else figure.append(miss);
      figure.append(caption);
      views.append(figure);
    }
    card.append(heading, meta);
    const {area,highway,lat,lon}=group;
    const corridor=highway==='5'&&lat>=49.35&&lat<=50.12&&lon>=-121.48&&lon<=-120.72
      ? 'Coquihalla' : highway==='1'&&lat>=49.40&&lat<=50.24&&lon>=-121.60&&lon<=-121.27?'Fraser Canyon':'';
    if(area==='bc'&&corridor){
      const link=document.createElement('a');
      link.href='https://coolcode.ca/roadpulse/?view=history&road='+highway;
      link.textContent='Explore '+corridor+' incident dates in Road Pulse →';
      card.append(link);
    }
    card.append(views);
    frames.append(card);
  }
  const left = groups.length - shown.length;
  more.hidden = left <= 0;
  more.textContent = "Show more ("+left.toLocaleString("en-CA")+" left)";
}

function anchor(url, label) {
  const a = document.createElement("a");
  a.href = url;
  a.rel = "noreferrer noopener";
  a.textContent = label;
  return a;
}

function render() {
  state.shown = state.limit;
  state.pinned = null;
  const groups = matches();
  const asked = queryInput.value.trim();
  const count = groups.length.toLocaleString("en-CA");
  const placed = groups.length === 1 ? "camera site" : "camera sites";
  const dates = new Set(Object.values(state.sources).map(source => source.retrieved));
  const date = state.area ? state.sources[state.area].retrieved : [...dates].sort()[0];
  const label = !state.area && dates.size > 1 ? "Oldest list" : "List saved";
  const filteredOut = !groups.length && inlineOnly.checked && state.cameras.some(camera =>
    (!state.area || state.area === camera.area) && cameraMatches(camera, queryInput.value));
  finding.textContent = filteredOut ?
    "These pictures open at the source. Clear the checkbox above to see the links." : count+" "+placed+(asked ? " for “"+asked+"”" : "")+". "+
    (groups.length ? label+" "+formatWhen(date)+". Check each picture’s own timestamp." :
      "Try a shorter place name, clear the search or choose another area.");
  for (const button of areas.querySelectorAll("button")) {
    button.setAttribute("aria-pressed", String(button.dataset.area === state.area));
  }
  for (const button of presets.querySelectorAll("button")) {
    button.setAttribute("aria-pressed", String(button.dataset.query === asked));
  }
  const params = new URLSearchParams({area:state.area,q:asked});
  if (inlineOnly.checked) params.set("inline","1");
  document.querySelector("#share").href = "#"+params;
  const externalOnly = groups.length && groups.every(group => group.views.every(camera => !imageUrl(camera)));
  document.querySelector("#reload").hidden = Boolean(externalOnly);
  document.querySelector("#reload").disabled = !groups.length;
  if (externalOnly) finding.textContent += " These pictures open at the source. Select a pin or a link below.";
  document.querySelector("#jump").hidden = !groups.length;
  drawMap(groups);
  drawFrames(groups);
}

function select(area, query, save=true) {
  state.area = Object.hasOwn(state.sources,area) ? area : "";
  queryInput.value = query;
  clear(presets);
  const suggestions = state.area ? state.sources[state.area].presets :
    Object.values(state.sources).map(source => source.presets?.[0]).filter(Boolean);
  for (const preset of [...(suggestions || []),{label:"Show all",query:""}]) {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.query = preset.query;
    button.textContent = preset.label;
    button.addEventListener("click", () => {
      queryInput.value = preset.query;
      changed();
    });
    presets.append(button);
  }
  if (save) changed();
  else render();
}

function changed() {
  remember();
  render();
  // Fragments stay out of HTTP requests. Replace the current entry while typing.
  history.replaceState(null, "", document.querySelector("#share").href);
}

function readSelection() {
  const params = new URLSearchParams(location.hash.slice(1));
  inlineOnly.checked = params.get("inline")==="1";
  if (params.has("area") || params.has("q")) select(params.get("area"),params.get("q") || "",false);
  else select(recall("area"),recall("query") ?? state.sources.bc?.presets?.[0]?.query ?? "Langley",false);
}

async function read(path) {
  const r = await fetch(new URL(path,import.meta.url));
  if (!r.ok) throw Error("Missing directory");
  return r.json();
}

async function main() {
  try {
    state.config = await read("./config.json?v=20261207c");
    state.limit = Number(state.config.placeLimit) || 12;
    const definitions = state.config.areas || {bc:{label:"British Columbia",credit:"DriveBC",source:"https://www.drivebc.ca/",presets:state.config.presets}};
    const status = await read("./data/status.json").catch(()=>null);
    const keys = Object.keys(definitions);
    const lists = await Promise.all(keys.map(key => read("./data/"+(key==="bc"?"cameras":key)+".json").catch(()=>null)));
    const warnings = [];
    for (const [index,key] of keys.entries()) {
      const file = lists[index], source = definitions[key];
      if (!file?.cameras?.length) {
        warnings.push(source.label+" could not be loaded.");
        continue;
      }
      state.sources[key] = {...source,retrieved:file.retrieved};
      state.cameras.push(...file.cameras.map(camera => ({...camera,area:key,areaName:source.label})));
      const retained = status?.areas?.[key]?.retained && status.areas[key].retrieved === file.retrieved;
      if (retained) warnings.push(source.label+" is using its earlier directory from "+formatWhen(file.retrieved)+".");
      const row = document.createElement("li");
      row.append(anchor(file.source || source.source,source.label), " · "+file.cameras.length.toLocaleString("en-CA")+" cameras · "+formatWhen(file.retrieved));
      document.querySelector("#sources").append(row);
    }
    if (!state.cameras.length) throw Error("No directories");
    const warning = document.querySelector("#unavailable");
    warning.hidden = !warnings.length;
    warning.textContent = warnings.join(" ");
  } catch {
    finding.textContent = "The camera lists could not be read. Try reloading or use the official road links below.";
    map.hidden = true;
    return;
  }
  for (const [key,source] of [["",{label:"All areas"}],...Object.entries(state.sources)]) {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.area = key;
    button.textContent = source.label;
    button.addEventListener("click",()=>select(key,""));
    areas.append(button);
  }
  inlineOnly.addEventListener("change", changed);
  queryInput.addEventListener("input", changed);
  more.addEventListener("click", () => {
    state.shown += state.limit;
    drawFrames(state.pending);
  });
  document.querySelector("#reload").addEventListener("click",()=>drawFrames(state.pending,true));
  document.querySelector("#jump").addEventListener("click",()=>{ frames.focus(); frames.scrollIntoView({block:"start"}); });
  window.addEventListener("resize", () => { if (state.map) state.map.resize(); });
  window.addEventListener("hashchange",()=>{ if (!location.hash || location.hash.includes("=")) readSelection(); });
  readSelection();
}

main();
