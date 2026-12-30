# Elevation map files
Terrain, land and aerial photo files for an Android app's offline map (lower 48 states), published as releases of this repository.

- Terrain: [AWS Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) (Mapzen; USGS 3DEP, SRTM, GMTED2010, ETOPO1).
- Forests, water and names: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL, in the
  [OpenMapTiles](https://openmaptiles.org/) layout (CC-BY), built with [Planetiler](https://github.com/onthegomap/planetiler).
- Aerial photos: [USGS The National Map](https://www.usgs.gov/programs/national-geospatial-program/national-map), public domain.
  Map services and data available from U.S. Geological Survey, National Geospatial Program; USDA, USGS The National Map: Orthoimagery.

A push that changes `scripts/offline/release.json` builds a new release. `photos.json` does the same for the photos.
