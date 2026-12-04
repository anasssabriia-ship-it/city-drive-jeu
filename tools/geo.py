"""Latitude / longitude (WGS84) -> game coordinates (x east, z south, m).

The city model is in UTM zone 29N (its grid north is turned ~0.8 degrees
from true north at Casablanca); the game origin is fixed by the Hassan II
Mosque, adjusted on the Twin Center and the Zerktouni underpass (a few m).
"""
import math


def utm(lat, lon, zone=29):
    """WGS84 -> UTM (easting, northing), m."""
    a, f, k0 = 6378137.0, 1 / 298.257223563, 0.9996
    e2 = f * (2 - f)
    ep2 = e2 / (1 - e2)
    lon0 = math.radians(-183 + 6 * zone)
    phi, lam = math.radians(lat), math.radians(lon)
    n = a / math.sqrt(1 - e2 * math.sin(phi) ** 2)
    t = math.tan(phi) ** 2
    c = ep2 * math.cos(phi) ** 2
    A = math.cos(phi) * (lam - lon0)
    e4, e6 = e2 * e2, e2 ** 3
    m = a * ((1 - e2 / 4 - 3 * e4 / 64 - 5 * e6 / 256) * phi - (3 * e2 / 8 + 3 * e4 / 32 + 45 * e6 / 1024) * math.sin(2 * phi)
             + (15 * e4 / 256 + 45 * e6 / 1024) * math.sin(4 * phi) - (35 * e6 / 3072) * math.sin(6 * phi))
    x = k0 * n * (A + (1 - t + c) * A ** 3 / 6 + (5 - 18 * t + t * t + 72 * c - 58 * ep2) * A ** 5 / 120) + 500000
    y = k0 * (m + n * math.tan(phi) * (A * A / 2 + (5 - t + 9 * c + 4 * c * c) * A ** 4 / 24
                                       + (61 - 58 * t + t * t + 600 * c - 330 * ep2) * A ** 6 / 720))
    return x, y


_E0, _N0 = utm(33.60822, -7.63247)   # Hassan II Mosque = game (43.5, -409.5)
_DX, _DZ = 43.5 - 8.0, -409.5 - 0.5  # + adjustment (Twin Center, underpass)


def to_game(lat, lon):
    e, n = utm(lat, lon)
    return e - _E0 + _DX, -(n - _N0) + _DZ
