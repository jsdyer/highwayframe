#!/usr/bin/env python3
"""Refresh each official camera directory independently. Never download pictures."""
import csv
import html
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def number(value):
    try:
        value = float(value)
        return round(value, 5) if math.isfinite(value) else None
    except (TypeError, ValueError):
        return None


def drivebc(text):
    cameras = []
    for row in csv.DictReader(text.splitlines()):
        ident = (row.get("id") or "").strip()
        if not ident.isdigit():
            continue
        lat, lon = number(row.get("latitude")), number(row.get("longitude"))
        if lat is None or lon is None or not (48 <= lat <= 60 and -140 <= lon <= -114):
            lat = lon = None
        image = (row.get("links_imageURL") or "").strip()
        page = (row.get("links_camDetailsPage") or "").strip()
        if not image.startswith("https://www.drivebc.ca/"):
            image = f"https://www.drivebc.ca/images/{ident}.jpg"
        if not page.startswith("https://www.drivebc.ca/"):
            page = f"https://www.drivebc.ca/cameras/{ident}"
        cameras.append({
            "id": ident,
            "group": (row.get("cam_group") or ident).strip(),
            "name": " ".join((row.get("camName") or "").split()),
            "highway": (row.get("highway_number") or "").strip(),
            "caption": " ".join((row.get("caption") or "").split()),
            "region": (row.get("region_name") or "").strip(),
            "orientation": (row.get("orientation") or "").strip(),
            "image": image,
            "page": page,
            "lat": lat,
            "lon": lon,
        })
    return sorted(cameras, key=lambda c: (c["highway"], c["name"], c["id"]))


def city(ident, name, region, image, point, limits):
    lon, lat = map(number, point[:2])
    west, south, east, north = limits
    if not name or lon is None or lat is None or not (west < lon < east and south < lat < north):
        raise ValueError(f"Unexpected city camera location for {ident}")
    return dict(id=ident, name=name.strip(), region=region, image=image, lat=lat, lon=lon)


def calgary(text):
    rows = json.loads(text)
    if len(rows) >= 5000:
        raise ValueError("Check the Calgary export limit")
    for row in rows:
        image = row["camera_url"]["url"]
        match = re.fullmatch(r"https://trafficcam\.calgary\.ca/loc(\d+)\.jpg", image)
        if not match:
            raise ValueError("Unexpected Calgary picture address")
        yield city(match[1], row["camera_location"], row.get("quadrant", ""), image,
                   row["point"]["coordinates"], (-115, 50, -113, 52))


def toronto(text):
    for feature in json.loads(text)["features"]:
        row = feature["properties"]
        ident = str(row["REC_ID"])
        image = row["IMAGEURL"]
        prefix = "https://opendata.toronto.ca/transportation/tmc/rescucameraimages/CameraImages/"
        if not ident.isdigit() or image != f"{prefix}loc{ident}.jpg":
            raise ValueError("Unexpected Toronto picture address")
        name = " & ".join(x for x in (row["MAINROAD"], row["CROSSROAD"]) if x)
        geometry = feature["geometry"]
        if geometry["type"] == "MultiPoint":
            point, = geometry["coordinates"]
        elif geometry["type"] == "Point":
            point = geometry["coordinates"]
        else:
            raise ValueError("Expected a Toronto camera point")
        yield city(ident, name, "", image, point, (-80, 43, -78, 45))


def nova_scotia(text):
    # Match a detail link and image within its own card. The directory supplies
    # highway descriptions but no coordinates. Never guess a point from a name.
    cards = re.split(r'<div\s+class="imageSingle">', text, flags=re.I)
    for card in cards[1:]:
        link = re.search(
            r"""href=(["'])cameradetails\.asp\?id=(.+?)\1>\s*<img\s+src=(["'])(.+?)\3""",
            card, re.I,
        )
        footer = re.search(r'<div\s+class="footer">(.*?)</div>', card, re.I | re.S)
        if not link or not footer:
            raise ValueError("Nova Scotia camera card changed")
        ident, image = map(html.unescape, link.group(2, 4))
        if not re.fullmatch(r"https://novascotia\.ca/tran/webcam/secure/images/rwis_cam/[\w '\-]+\.jpg", image):
            raise ValueError(f"Unexpected Nova Scotia picture address for {ident}")
        label = " ".join(html.unescape(re.sub("<[^>]+>", " ", footer[1])).split())
        name, _, location = label.partition(" (")
        route = re.search(r"\b(?:Hwy\.?|Highway|Trunk)\s*(\d+)\b", label, re.I)
        unavailable = image.lower().endswith("/outoforder.jpg")
        yield dict(id=ident, name=name, highway=route[1] if route else "", region=location.rstrip(")"),
                   unavailable=unavailable, image="" if unavailable else quote(image, safe=":/"),
                   page="https://novascotia.ca/tran/cameras/cameradetails.asp?id="+quote(ident))


def vancouver(text):
    for row in json.loads(text):
        point = row["geo_point_2d"]
        if not re.fullmatch(r"https://trafficcams\.vancouver\.ca/[\w-]+\.htm", row["url"]):
            raise ValueError("Unexpected Vancouver camera link")
        yield dict(city(row["mapid"], row["name"], row["geo_local_area"] or "", "",
                        [point["lon"], point["lat"]], (-124, 49, -122, 50)), page=row["url"])


def features(text):
    data = json.loads(text)
    if data.get("exceededTransferLimit"):
        raise ValueError("Incomplete ArcGIS directory")
    for feature in data["features"]:
        point = feature["geometry"]
        yield feature["attributes"], [point["x"], point["y"]]


def newfoundland(text):
    # The province's map points to raw stills. Its separate camera pages
    # include useful context and sometimes use different names. Review new sites.
    pages = json.loads((ROOT / "scripts/nl_pages.json").read_text())
    for row, point in features(text):
        if row["CamType"] != "CAM":
            continue  # Omit message signs.
        name = row["location"]
        slug = pages[name]
        region = "Labrador" if slug in {
            "cacheriver-amec", "cartwrightjunction", "chateaupond", "churchillfalls",
            "crookslake", "happyvalleygoosebay", "lanseauloup", "rangerlake-amec",
            "trans-labrador", "wabush",
        } else "Island of Newfoundland"
        display = {"Grand Falls": "Grand Falls–Windsor", "Cartwright": "Cartwright Junction"}.get(name, name)
        yield dict(city(str(row["objectid"]), display, region, "", point, (-68, 46, -52, 61)),
                   page="https://www.gov.nl.ca/ti/roads/cameras/"+slug+"/")


def surrey(text):
    for row, point in features(text):
        if not row["LOCATION"] or not (row["IMAGE"] or "").strip().endswith(".jpg"):
            continue  # Only named intersections with a published JPEG.
        page = quote(row["IMAGE"].strip(), safe=":/")
        if page.startswith("https://cosmos.surrey.ca/TrafficCameraImages/"):
            continue  # Legacy image host returned errors during verification.
        if not re.fullmatch(r"https://stcameleonprod\.blob\.core\.windows\.net/prodcameleon-blob/TMCNVR\d+/[\w%-]+\.jpg", page):
            raise ValueError("Unexpected Surrey camera link")
        name = row["LOCATION"].strip()
        yield dict(city(str(row["OBJECTID"]), name, "", "", point, (-124, 48, -122, 50)),
                   page=page, group=name, orientation=row["CAMERA_NAME"])


READERS = {"bc": drivebc, "calgary": calgary, "toronto": toronto, "ns": nova_scotia,
           "nl": newfoundland, "van": vancouver, "surrey": surrey}


def collect(area, config, fetch=urlopen):
    with fetch(config["feed"], timeout=90) as response:
        text = response.read().decode("utf-8-sig")
    cameras = list(READERS[area](text))
    if len(cameras) < config["minimum"] or len({row["id"] for row in cameras}) != len(cameras):
        raise ValueError(f"Check {len(cameras)} camera records for missing or repeated entries")
    if area != "bc":
        cameras.sort(key=lambda row: row["name"].casefold())
    return dict(source=config["source"], retrieved=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                cameras=cameras)


def save(path, payload):
    temp = path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":"))+"\n", encoding="utf-8")
    temp.replace(path)


def refresh(root=ROOT, fetch=urlopen):
    areas = json.loads((root / "web/config.json").read_text())["areas"]
    folder = root / "web/data"
    folder.mkdir(parents=True, exist_ok=True)
    reports = {}
    highways = set()
    for area, config in areas.items():
        path = folder / ("cameras.json" if area == "bc" else area+".json")
        try:
            data = collect(area, config, fetch)
        except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
            if not path.exists():
                raise
            print(f"::warning::Kept previous {area} list. {error}")
            data = json.loads(path.read_text())
            retained = True
        else:
            save(path, data)
            retained = False
        reports[area] = dict(retrieved=data["retrieved"], cameras=len(data["cameras"]), retained=retained)
        highways.update((area, row["highway"]) for row in data["cameras"] if row.get("highway"))
        print(area, reports[area])
    save(folder / "status.json", dict(retrieved=min(r["retrieved"] for r in reports.values()),
                                     cameras=sum(r["cameras"] for r in reports.values()),
                                     highways=len(highways), areas=reports))
    if all(r["retained"] for r in reports.values()):
        raise SystemExit("No source refreshed. Keeping the last published edition.")


if __name__ == "__main__":
    refresh()
