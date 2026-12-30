"""Convert between WGS84 coordinates and the British National Grid."""

from __future__ import annotations

from math import atan2, cos, hypot, radians, sin, sqrt, tan

# Ellipsoid semi-axes in metres.
_WGS84 = (6378137.0, 6356752.314245)
_AIRY_1830 = (6377563.396, 6356256.909)

# National Grid projection.
_SCALE = 0.9996012717
_ORIGIN_LAT, _ORIGIN_LON = radians(49), radians(-2)
_FALSE_EASTING, _FALSE_NORTHING = 400000, -100000

_METRES_PER_DEGREE = 111_320  # of latitude, roughly


def latlon_to_grid(lat: float, lon: float) -> tuple[int, int]:
    """Return the easting and northing in metres, accurate to within about 10 m."""
    return _project(*_wgs84_to_osgb36(radians(lat), radians(lon)))


def grid_to_latlon(easting: int, northing: int) -> tuple[float, float]:
    """Return the latitude and longitude, by correcting an estimate until it matches."""
    lat, lon = 56.0, -4.0
    for _ in range(6):
        e, n = latlon_to_grid(lat, lon)
        lat += (northing - n) / _METRES_PER_DEGREE
        lon += (easting - e) / (_METRES_PER_DEGREE * cos(radians(lat)))
    return round(lat, 6), round(lon, 6)


def _wgs84_to_osgb36(lat: float, lon: float) -> tuple[float, float]:
    """Shift between datums with Ordnance Survey's published Helmert transformation."""
    a, b = _WGS84
    e2 = 1 - (b / a) ** 2
    nu = a / sqrt(1 - e2 * sin(lat) ** 2)
    x, y, z = nu * cos(lat) * cos(lon), nu * cos(lat) * sin(lon), nu * (1 - e2) * sin(lat)

    s = 1 + 20.4894e-6
    rx, ry, rz = (radians(-r / 3600) for r in (0.1502, 0.2470, 0.8421))
    x, y, z = (
        -446.448 + s * x - rz * y + ry * z,
        125.157 + rz * x + s * y - rx * z,
        -542.060 - ry * x + rx * y + s * z,
    )

    a, b = _AIRY_1830
    e2 = 1 - (b / a) ** 2
    p = hypot(x, y)
    lat = atan2(z, p * (1 - e2))
    for _ in range(5):
        nu = a / sqrt(1 - e2 * sin(lat) ** 2)
        lat = atan2(z + e2 * nu * sin(lat), p)
    return lat, atan2(y, x)


def _project(lat: float, lon: float) -> tuple[int, int]:
    """Transverse Mercator projection, as given in Ordnance Survey's guide."""
    a, b = _AIRY_1830
    e2 = 1 - (b / a) ** 2
    n = (a - b) / (a + b)
    nu = a * _SCALE / sqrt(1 - e2 * sin(lat) ** 2)
    rho = a * _SCALE * (1 - e2) / (1 - e2 * sin(lat) ** 2) ** 1.5
    eta2 = nu / rho - 1

    d, t = lat - _ORIGIN_LAT, lat + _ORIGIN_LAT
    arc = (
        b
        * _SCALE
        * (
            (1 + n + 5 / 4 * n**2 + 5 / 4 * n**3) * d
            - (3 * n + 3 * n**2 + 21 / 8 * n**3) * sin(d) * cos(t)
            + (15 / 8 * n**2 + 15 / 8 * n**3) * sin(2 * d) * cos(2 * t)
            - 35 / 24 * n**3 * sin(3 * d) * cos(3 * t)
        )
    )

    tan2 = tan(lat) ** 2
    dl = lon - _ORIGIN_LON
    northing = (
        arc
        + _FALSE_NORTHING
        + nu / 2 * sin(lat) * cos(lat) * dl**2
        + nu / 24 * sin(lat) * cos(lat) ** 3 * (5 - tan2 + 9 * eta2) * dl**4
        + nu / 720 * sin(lat) * cos(lat) ** 5 * (61 - 58 * tan2 + tan2**2) * dl**6
    )
    easting = (
        _FALSE_EASTING
        + nu * cos(lat) * dl
        + nu / 6 * cos(lat) ** 3 * (nu / rho - tan2) * dl**3
        + nu
        / 120
        * cos(lat) ** 5
        * (5 - 18 * tan2 + tan2**2 + 14 * eta2 - 58 * tan2 * eta2)
        * dl**5
    )
    return round(easting), round(northing)
