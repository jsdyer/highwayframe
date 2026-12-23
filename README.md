# Highway Frame

[Open Highway Frame](https://coolcode.ca/highwayframe/) to browse road cameras across seven official directories.

<!-- coolcode:guide -->
Search Langley, Deerfoot Trail, the Gardiner Expressway or Seal Island. Try Wabush in Labrador, Cambie Street in Vancouver or 152 Street in Surrey to open pictures at the source. Use the checkbox to limit the map and list to pictures shown here. A shared search keeps that choice. Select a map dot or browse the list. Nova Scotia has a list without map pins. Check each picture’s timestamp. For Coquihalla Summit or Boston Bar, open the camera card’s Road Pulse link for a calendar of past incident reports along the same corridor.
<!-- /coolcode:guide -->

## Reading the list

Choose an area to clear the old search. All areas searches across all seven directories. A highway number on its own matches the listed route exactly, so 1 excludes 10. Some entries only name a street or place. The city directories cover Vancouver, Surrey, Calgary and Toronto, with wider travel reports linked to the provincial 511 sites. For example, open [Gardiner cameras](https://coolcode.ca/highwayframe/#area=toronto&q=Gardiner) or [Seal Island](https://coolcode.ca/highwayframe/#area=ns&q=Seal+Island).

The browser groups DriveBC directions by site and keeps different providers separate. A map dot jumps to the corresponding pictures without loading all the earlier results. Nova Scotia supplies labels without coordinates in this directory, so its pictures stay in the list. The dates describe directory checks. Operators can delay or withdraw a picture, and a returned image may itself be an outage notice. Check [Road Pulse](https://coolcode.ca/roadpulse/) and official reports before travelling.

Search terms stay in the URL fragment and local browser storage. Opening a shared link does not overwrite the remembered search. Map tiles come from [OpenFreeMap](https://openfreemap.org/) Positron using OpenStreetMap, drawn with MapLibre GL 5.15.0 in `web/vendor/` (BSD-3-Clause). Pictures load directly from the operator. The repository holds links and directory fields only.

## Which cameras appear here?

The count above the map separates individual views shown here from links that open elsewhere. Several views can share one site. The checkbox filters both pins and cards and is included in shared links as `inline=1`. It tests whether the directory has an approved inline URL. It cannot guarantee that an operator is serving a current picture.

DriveBC, Calgary, Toronto and Nova Scotia stills load directly. The [Vancouver terms](https://vancouver.ca/your-government/terms-of-use.aspx), [Surrey conditions](https://www.surrey.ca/about-surrey/accessibility-services/using-surreyca/conditions-of-use) and [provincial copyright notice](https://www.gov.nl.ca/disclaimer/) did not establish specific image reuse permission for all three other directories. We link out pending clarification. Directory metadata and photographs can have different terms. Revisit each source separately when adding permission or an approved image feed.

## Sources and reuse

* [Newfoundland and Labrador highway cameras](https://www.gov.nl.ca/ti/roads/cameras/). Contains information licensed under the [Open Government Licence – Newfoundland and Labrador](https://opendata.gov.nl.ca/public/opendata/page/?page-id=licence). The provincial map supplies camera points. Update `scripts/nl_pages.json` against the directory when locations change. Message signs are excluded.
* [City of Vancouver camera links](https://opendata.vancouver.ca/explore/dataset/web-cam-url-links/table/). Contains information licensed under the [Open Government Licence – Vancouver](https://opendata.vancouver.ca/pages/licence/).
* [City of Surrey traffic camera locations](https://gisservices.surrey.ca/arcgis/rest/services/Public/Transportation/MapServer/2). Only named city-owned views on the current image service are included. The older Cosmos links failed spot checks. Views at the same named intersection share a pin. Some stills may be offline.
* [DriveBC HighwayCams](https://catalogue.data.gov.bc.ca/dataset/bc-highwaycams), Open Government Licence – British Columbia.
* [Calgary traffic cameras](https://data.calgary.ca/Transportation-Transit/Traffic-Cameras/k7p9-kppz). Contains information licensed under the [Open Government Licence – City of Calgary](https://data.calgary.ca/d/Open-Data-Terms/u45n-7awa).
* [Toronto traffic cameras](https://open.toronto.ca/dataset/a3309088-5fd4-4d34-8297-77c8301840ac/). Contains information licensed under the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/). The viewer uses each camera’s current image URL, excluding directional comparison photos.
* [Nova Scotia Public Works](https://novascotia.ca/tran/cameras/all.asp). Crown copyright © Government of Nova Scotia. This independent, unofficial, non-commercial viewer displays unmodified images with credit. The province has no affiliation with this viewer and does not endorse it. Review the [provincial terms](https://www.novascotia.ca/copyright) before reuse. Obtain permission or omit the Nova Scotia source before any commercial use.

Nova Scotia sometimes lists a camera with an out-of-order placeholder. Highway Frame keeps its official page and labels the outage as of the last directory check. A later working listing restores the picture automatically.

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

GitHub Actions schedules refreshes through [refresh.yml](.github/workflows/refresh.yml). GitHub can disable public schedules after 60 days of inactivity. The weekly [schedule guard](.github/workflows/schedule-guard.yml) asks GitHub to keep the listed workflows and the guard itself enabled. It can restore workflows disabled for inactivity, respects manual disables and never collects data.

The [CoolCode VPS watchdog](https://github.com/jsdyer/jsdyer.github.io/tree/main/services/refresh-watchdog) checks the central registry every five minutes. With GitHub App access, it can request an overdue run through GitHub Actions after a grace period. A dispatch alone does not confirm publication. Compare the [run history](https://github.com/jsdyer/highwayframe/actions) with the [published freshness data](https://coolcode.ca/highwayframe/data/status.json).
<!-- /schedule-reliability -->
