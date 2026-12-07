// Keep transformations separate from the DOM so they can be tested directly.

export function formatWhen(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value || "date not published");
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "UTC",
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date).replace(/\./g, "")+" UTC";
}

function fold(value) {
  return String(value || "").normalize("NFD").replace(/\p{M}/gu, "").toLowerCase()
    .replace(/[’']/g, "").replace(/[^a-z0-9]+/g, " ").trim();
}

export function cameraMatches(camera, query) {
  const clean = fold(query).replace(/\b(?:highway|hwy|trunk)\s*(\d+[a-z]?)\b/g, "$1");
  const highway = fold(camera.highway);
  if ((highway || /^(highway|hwy|trunk)/.test(fold(query))) && /^\d+[a-z]?$/.test(clean)) return highway === clean;
  const words = fold([camera.name, camera.caption, camera.region, camera.areaName, camera.area, highway].join(" "));
  return clean.split(" ").every(term => /^\d+[a-z]?$/.test(term)
    ? new RegExp(`(?:^| )${term}(?: |$)`).test(words)
    : words.includes(term));
}

export function siteName(name) {
  const trimmed = String(name || "").trim();
  return trimmed.replace(/\s+[-–]\s+[NSEW]{1,3}$/i, "").trim() || trimmed;
}

export function groupCameras(cameras) {
  const groups = new Map();
  for (const camera of cameras || []) {
    const local = String(camera.group || camera.id || "");
    if (!local) continue;
    const id = (camera.area || "bc") + ":" + local;
    let group = groups.get(id);
    if (!group) {
      group = {
        id,
        area: camera.area || "bc",
        name: siteName(camera.name),
        highway: camera.highway || "",
        region: camera.region || "",
        lat: Number.isFinite(camera.lat) ? camera.lat : null,
        lon: Number.isFinite(camera.lon) ? camera.lon : null,
        views: [],
      };
      groups.set(id, group);
    }
    group.views.push(camera);
    if (group.lat == null && Number.isFinite(camera.lat) && Number.isFinite(camera.lon)) {
      group.lat = camera.lat;
      group.lon = camera.lon;
    }
  }
  for (const group of groups.values()) {
    group.views.sort((a, b) => String(a.orientation).localeCompare(String(b.orientation)));
  }
  return [...groups.values()];
}

const images = {
  bc: /^https:\/\/www\.drivebc\.ca\/images\/\d+\.jpg$/,
  calgary: /^https:\/\/trafficcam\.calgary\.ca\/loc\d+\.jpg$/,
  toronto: /^https:\/\/opendata\.toronto\.ca\/transportation\/tmc\/rescucameraimages\/CameraImages\/loc\d+\.jpg$/,
  ns: /^https:\/\/novascotia\.ca\/tran\/webcam\/secure\/images\/rwis_cam\/[\w%'-]+\.jpg$/,
};

export function imageUrl(camera) {
  const area = camera?.area || "bc";
  if (Object.hasOwn(images, area) && images[area].test(camera.image)) return camera.image;
  return area === "bc" && /^\d+$/.test(camera.id) ? `https://www.drivebc.ca/images/${camera.id}.jpg` : "";
}

export function cameraPage(camera) {
  if ((camera.area || "bc") === "bc" && camera.page?.startsWith("https://www.drivebc.ca/")) return camera.page;
  if (camera.area === "ns" && camera.page?.startsWith("https://novascotia.ca/tran/cameras/cameradetails.asp?id=")) return camera.page;
  const page = camera.page || "";
  if (camera.area === "van" && /^https:\/\/trafficcams\.vancouver\.ca\/[\w-]+\.htm$/.test(page)) return page;
  if (camera.area === "nl" && /^https:\/\/www\.gov\.nl\.ca\/ti\/roads\/cameras\/[a-z-]+\/$/.test(page)) return page;
  if (camera.area === "surrey" && /^https:\/\/stcameleonprod\.blob\.core\.windows\.net\/prodcameleon-blob\/TMCNVR\d+\/[\w%-]+\.jpg$/.test(page)) return page;
  return imageUrl(camera);
}

export function boundsFor(groups) {
  const placed = (groups || []).filter((group) => Number.isFinite(group.lat) && Number.isFinite(group.lon));
  if (!placed.length) return null;
  let minLat = 90;
  let maxLat = -90;
  let minLon = 180;
  let maxLon = -180;
  for (const group of placed) {
    minLat = Math.min(minLat, group.lat);
    maxLat = Math.max(maxLat, group.lat);
    minLon = Math.min(minLon, group.lon);
    maxLon = Math.max(maxLon, group.lon);
  }
  const latPad = Math.max((maxLat - minLat) * 0.14, 0.02);
  const lonPad = Math.max((maxLon - minLon) * 0.14, 0.02);
  return { minLat: minLat - latPad, maxLat: maxLat + latPad, minLon: minLon - lonPad, maxLon: maxLon + lonPad };
}

export function project(group, bounds, width, height) {
  const x = ((group.lon - bounds.minLon) / (bounds.maxLon - bounds.minLon)) * width;
  const y = ((bounds.maxLat - group.lat) / (bounds.maxLat - bounds.minLat)) * height;
  return [x, y];
}
