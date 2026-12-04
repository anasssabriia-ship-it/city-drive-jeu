"""WGS84 -> the existing city mesh, including its measured affine correction.

Do not change geo.to_game: several existing pipelines apply this correction separately.
"""
import json
from pathlib import Path
from geo import to_game as to_utm_game
AFFINE=json.loads(Path(__file__).with_name('osm_to_city.json').read_text())['affine']
def from_utm_game(x,z):
    a,b=AFFINE
    return a[0]*x+a[1]*z+a[2],b[0]*x+b[1]*z+b[2]
def to_city(lat,lon):
    return from_utm_game(*to_utm_game(lat,lon))
