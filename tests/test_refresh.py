import io
import json
from pathlib import Path
import tempfile
import unittest

from scripts.refresh import newfoundland, nova_scotia, refresh, surrey, toronto, vancouver


class RegionalDirectories(unittest.TestCase):
    def test_nova_scotia_preserves_source_link_without_guessing_coordinates(self):
        text = """<div class="imageSingle">
          <a href="cameradetails.asp?id=Seal Island - East">
            <img src="https://novascotia.ca/tran/webcam/secure/images/rwis_cam/Seal Island_2.jpg">
          </a><div class="footer">Seal Island - East<br>(Hwy. 105)</div></div>"""
        row, = nova_scotia(text)
        self.assertEqual(row["highway"], "105")
        self.assertIn("Seal%20Island", row["page"])
        self.assertNotIn("lat", row)
        with self.assertRaises(ValueError):
            list(nova_scotia(text.replace("novascotia.ca", "example.org")))

    def test_nova_scotia_outage_keeps_the_station_and_validates_both_quote_styles(self):
        text = """<div class="imageSingle"><a href="cameradetails.asp?id=Point Cross">
          <img src='https://novascotia.ca/tran/webcam/secure/images/rwis_cam/OutofOrder.jpg'>
          </a><div class="footer">Point Cross</div></div>"""
        live = text.replace("Point Cross", "Another").replace("OutofOrder", "Another")
        outage, other = nova_scotia(text + live)
        self.assertTrue(outage["unavailable"])
        self.assertEqual(outage["image"], "")
        self.assertTrue(outage["page"].endswith("id=Point%20Cross"))
        self.assertFalse(other["unavailable"])
        self.assertTrue(other["image"].endswith("/Another.jpg"))
        with self.assertRaises(ValueError):
            list(nova_scotia(text.replace("novascotia.ca", "example.org")))

    def test_toronto_uses_current_image_and_only_single_points(self):
        feature = {"properties": {"REC_ID": 8001, "MAINROAD": "YORK", "CROSSROAD": "BREMNER",
                   "IMAGEURL": "https://opendata.toronto.ca/transportation/tmc/rescucameraimages/CameraImages/loc8001.jpg"},
                   "geometry": {"type": "MultiPoint", "coordinates": [[-79.38, 43.64]]}}
        def read():
            return list(toronto(json.dumps({"features": [feature]})))
        self.assertEqual(read()[0]["lat"], 43.64)
        feature["geometry"]["coordinates"].append([-79.4, 43.65])
        with self.assertRaises(ValueError):
            read()

    def test_new_city_record_and_partial_failure_keeps_actual_oldest_date(self):
        row = {"camera_location": "New crossing", "camera_url": {"url": "https://trafficcam.calgary.ca/loc404.jpg"},
               "point": {"coordinates": [-114.1, 51.1]}}
        def fetch(url, timeout):
            if url == "calgary":
                return io.BytesIO(json.dumps([row]).encode())
            return io.BytesIO(b"empty directory")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "web/data"
            folder.mkdir(parents=True)
            areas = {key: dict(minimum=1, feed=key, source=key) for key in ("calgary", "ns")}
            (root / "web/config.json").write_text(json.dumps({"areas": areas}))
            old = {"retrieved": "2026-01-01T00:00:00Z", "cameras": [{"id": "test"}]}
            (folder / "ns.json").write_text(json.dumps(old))
            refresh(root, fetch)
            status = json.loads((folder / "status.json").read_text())
            self.assertEqual(status["cameras"], 2)
            self.assertEqual(status["retrieved"], old["retrieved"])
            self.assertTrue(status["areas"]["ns"]["retained"])
            self.assertEqual(json.loads((folder / "ns.json").read_text()), old)
            saved = (folder / "calgary.json").read_text()
            self.assertIn("New crossing", saved)
            row["point"]["coordinates"].reverse()
            with self.assertRaises(SystemExit):
                refresh(root, fetch)
            self.assertEqual((folder / "calgary.json").read_text(), saved)

    def test_linked_directories_reject_untrusted_or_partial_data(self):
        with self.assertRaises(ValueError):
            list(vancouver(json.dumps([dict(geo_point_2d={}, url="https://example.org/a.htm")])))
        with self.assertRaises(ValueError):
            list(surrey(json.dumps(dict(exceededTransferLimit=True, features=[]))))
        row = dict(attributes=dict(location="Wabush", CamType="CAM", objectid=7),
                   geometry=dict(x=-66.9, y=52.9))
        def read():
            return list(newfoundland(json.dumps(dict(features=[row]))))
        self.assertEqual(read()[0]["page"], "https://www.gov.nl.ca/ti/roads/cameras/wabush/")
        row["attributes"]["location"] = "New site"
        with self.assertRaises(KeyError):
            read()
        row["attributes"]["CamType"] = "DMS"
        self.assertEqual(read(), [])

    def test_every_published_list_contributes_to_status(self):
        folder = Path(__file__).resolve().parents[1] / "web/data"
        status = json.loads((folder / "status.json").read_text())
        counts = []
        for area, report in status["areas"].items():
            data = json.loads((folder / ("cameras.json" if area == "bc" else area+".json")).read_text())
            self.assertEqual(report["retrieved"], data["retrieved"])
            self.assertEqual(report["cameras"], len(data["cameras"]))
            counts.append(report["cameras"])
        self.assertEqual(sum(counts), status["cameras"])
