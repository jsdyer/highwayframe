# Highway Frame

[Open Highway Frame](https://coolcode.ca/highwayframe/) to browse road cameras in four parts of Canada.

<!-- coolcode:guide -->
Try Langley, Calgary’s Deerfoot Trail, Toronto’s Gardiner Expressway or Nova Scotia’s Seal Island. Select a map dot or browse the pictures. Nova Scotia has a list without map pins. Check each picture’s timestamp.
<!-- /coolcode:guide -->

## Reading the list

Choose an area to clear the old search. All areas searches across the four directories. A highway number on its own matches the listed route exactly, so 1 excludes 10. Some entries only name a street or place. The city directories cover Calgary and Toronto, with wider travel reports linked to the provincial 511 sites. For example, open [Gardiner cameras](https://coolcode.ca/highwayframe/#area=toronto&q=Gardiner) or [Seal Island](https://coolcode.ca/highwayframe/#area=ns&q=Seal+Island).

The browser groups DriveBC directions by site and keeps different providers separate. A map dot jumps to the corresponding pictures without loading all the earlier results. Nova Scotia supplies labels without coordinates in this directory, so its pictures stay in the list. The dates describe directory checks. Operators can delay or withdraw a picture, and a returned image may itself be an outage notice. Check [Road Pulse](https://coolcode.ca/roadpulse/) and official reports before travelling.

Search terms stay in the URL fragment and local browser storage. Opening a shared link does not overwrite the remembered search. Map tiles come from [OpenFreeMap](https://openfreemap.org/) Positron using OpenStreetMap, drawn with MapLibre GL 5.15.0 in `web/vendor/` (BSD-3-Clause). Pictures load directly from the operator. The repository holds links and directory fields only.

## Sources and reuse

* [DriveBC HighwayCams](https://catalogue.data.gov.bc.ca/dataset/bc-highwaycams), Open Government Licence – British Columbia.
* [Calgary traffic cameras](https://data.calgary.ca/Transportation-Transit/Traffic-Cameras/k7p9-kppz). Contains information licensed under the [Open Government Licence – City of Calgary](https://data.calgary.ca/d/Open-Data-Terms/u45n-7awa).
* [Toronto traffic cameras](https://open.toronto.ca/dataset/a3309088-5fd4-4d34-8297-77c8301840ac/). Contains information licensed under the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/). The viewer uses each camera’s current image URL, excluding directional comparison photos.
* [Nova Scotia Public Works](https://novascotia.ca/tran/cameras/all.asp). Crown copyright © Government of Nova Scotia. This independent, unofficial, non-commercial viewer displays unmodified images with credit. The province has no affiliation with this viewer and does not endorse it. Review the [provincial terms](https://www.novascotia.ca/copyright) before reuse. Obtain permission or omit the Nova Scotia source before any commercial use.

## Expand or customize

[web/config.json](web/config.json) holds the area labels, official source and feed URLs, minimum directory sizes, suggested searches, street style and initial card limit. Edit an area's presets and rebuild to change its shortcuts. For another provider, verify image terms, add an area entry and reader in `scripts/refresh.py`, allow only its approved addresses in `web/model.mjs`, add attribution and test an example. Supply coordinates only where supported by the source. No API keys are needed.

```sh
python3 scripts/refresh.py
```

The weekly refresh writes `web/data/cameras.json` (the original DriveBC path), one JSON file for each added area and `web/data/status.json`. Older DriveBC files continue to work. Each list has its own check date. A failed source keeps its verified file and date with a warning while others can advance. A missing initial file or complete refresh failure stops publication. The status probe reports the oldest check and total number of camera entries, which can exceed the number of grouped sites. To refresh on GitHub, run **Refresh camera list**. The schedule is Mondays at 16:17 UTC. Ordinary pushes build from the checked-in lists.

Publish by enabling **Settings → Pages → GitHub Actions** and pushing to `main`. Check `https://coolcode.ca/highwayframe/`. After it is up, copy `tool.json` into `data/tools.json` in [jsdyer/jsdyer.github.io](https://github.com/jsdyer/jsdyer.github.io) and run `scripts/sync_guides.py --tool highwayframe` there before regenerating the hub README.

```sh
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
```

<!-- schedule-reliability -->
## Schedule reliability

Public GitHub repositories can have scheduled workflows disabled after 60 days of inactivity. A separate weekly [schedule guard](.github/workflows/schedule-guard.yml) calls GitHub's enable-workflow API for an explicit list of refresh workflows and itself. It can restore workflows disabled for inactivity, preserves manually disabled workflows, and runs independently of collection failures.

This is an interim mitigation, not a scheduling guarantee: GitHub does not document active-workflow renewal as a permanent exemption, and scheduled runs can be delayed or dropped. A scheduler on our own Linux server is the planned independent trigger. The guard does not collect data, create dummy commits, or change source/check timestamps; successful collection and published data freshness still need monitoring.
<!-- /schedule-reliability -->
