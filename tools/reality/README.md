# Corrections from real-world open data

`tools/reality_compare.py` compares the city model with open data over a zone
and writes `tools/reality/<zone>.json`; `tools/city_processing.py` applies every
file of this folder when the tiles are regenerated (`tools/tile_city.py`).

Inside a zone:
- **buildings** the real world has but the model lacks are added (extruded
  footprints, clipped along the roads; storeys from OpenStreetMap when tagged,
  else the median height of the model's buildings within 150 m);
- **buildings** of the model that neither source has are removed;
- **sidewalks** go from the curb to the building line (1.5–10 m, 3 m where no
  building faces the road) instead of a fixed 3 m band;
- **street trees** stand only within 4 m of a real tree (canopy crown or
  OpenStreetMap tree; the canopy map misses slim palms), and the other real
  crowns get a tree (on sidewalks with a tree pit, elsewhere without); the
  random palm scattering of `src/main.js` is off there (`REALITY_ZONES`);
- **bus stops** are Casabus totems at the OpenStreetMap stops (on the closest
  curb), instead of shelters placed at random.

## Green areas, whole city (`green.json`)

`tools/green_areas.py` takes the parks, gardens, lawns, golf courses and woods
of OpenStreetMap (`sources/osm_green.json`), leaves out what each tile already
has green (and its water, the sea) and writes the rest as polygons of the
`vegetation` or `forest` layer (woods, scrub). `tools/city_processing.py` adds
them everywhere (layers `map_5.osm_vegetation_green` / `map_5.osm_forest_green`:
grass texture and scattered trees like the model's own green areas).

```bash
python3 tools/green_areas.py tools/reality/sources/osm_green.json /tmp/green   # needs shapely >= 2, opencv
CITY_TILES_ONLY="<the 'tiles' of green.json, i_j,...>" blender -b --python tools/tile_city.py -- ...
```

Overpass query (bounding box 33.47,-7.76,33.68,-7.50, `out geom`):
`leisure~"^(park|garden|golf_course)$"`, `landuse~"^(grass|forest|meadow|village_green|recreation_ground)$"`,
`natural~"^(wood|scrub|grassland)$"` (ways and relations). The added green
layers are ignored when comparing, so reruns give the same result.

## Sources (zone extracts in `sources/`)

| Data | Source | Licence |
|---|---|---|
| Building footprints | Microsoft Global ML Building Footprints, quadkey 033112303 (`minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv`) | ODbL |
| Buildings (second evidence, storeys), bus stops, trees and tree rows | OpenStreetMap via Overpass (`overpass-api.de`) | ODbL |
| Tree canopy height, 1 m | Meta / WRI High Resolution Canopy Height Maps, tile 033112303 (`dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/`) | CC BY 4.0 |

Google Open Buildings does not cover Casablanca (its v3 Moroccan data stops
south of 30° N), and Google Maps data cannot be extracted (terms of service).

## Pilot zone (x, z from −1000 to 1000 m: corniche, Hassan II Mosque, start)

```bash
# CITY_BASE_TILES: tiles generated without tools/reality/ (the comparison
# must see the original model), e.g. a copy made before the first correction
CITY_BASE_TILES=../game_backups/tiles-avant-reality python3 tools/reality_compare.py pilot -1000 1000 -1000 1000 \
  tools/reality/sources/pilot_ms_buildings.geojsonl.gz tools/reality/sources/pilot_osm_buildings.json \
  tools/reality/sources/pilot_canopy.npz tools/reality/sources/pilot_osm_bus_stops.json \
  tools/reality/sources/pilot_osm_trees.json /tmp/pilot.png
CITY_TILES_ONLY="-1_0,0_0,-1_-1,0_-1" blender -b --python tools/tile_city.py -- 2025-M-049.fbx \
  assets/casablanca_tiles -900 3950 34.21592712402344 1000
python3 tools/build_map.py ...   # then redraw the map (see README.md)
```

The canopy extract is read from the remote GeoTIFF with rasterio (window of
the zone, EPSG:3857), saved as `height` (m, uint8) with the `lat` of each row
and `lon` of each column. Overpass queries: `node["highway"="bus_stop"]` and
`node["public_transport"="platform"]["bus"="yes"]`; `way["building"]` and
`relation["building"]` with `out geom`, over the zone's bounding box.
