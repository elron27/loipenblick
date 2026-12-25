"""Berechnet die Winterlandschaften der Themenseiten (loipen/generator/static/bilder/).

Kein Foto und keine Zeichnung: Hoehen aus den Terrain Tiles (z 13 nah, z 11 fern), Wald, Orte und Seen aus
ESA WorldCover 2021, darin unsere eigenen Loipenverlaeufe von der Live-Seite. Ein Strahl je Bildpunkt laeuft ueber das
Hoehenraster, Baeume sind kleine Kegel darauf. Nachtbilder beleuchten nur die Loipen, die als Nachtloipe gemeldet sind.

Braucht zusaetzlich zu requirements.txt: numba scipy pillow rasterio. Laeuft nur von Hand, nicht auf dem NAS:

    python scripts/landschaft.py toblach               # Blickrichtungen zum Aussuchen (Kontaktabzug)
    python scripts/landschaft.py --bild ramsau johann  # fertige Bilder aus config/landschaften.yaml
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import math
import sys
import urllib.request
from pathlib import Path
from typing import NamedTuple

import numpy as np
import rasterio
import yaml
from numba import njit, prange
from PIL import Image, ImageDraw
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT
from scipy import ndimage as nd

LIVE = "https://loipen-blick.de/"
KACHELN = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium"
WORLDCOVER = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_"
REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from loipen.generator.themen import _beleuchtet  # noqa: E402

LISTE = REPO / "config/landschaften.yaml"
ZIEL = REPO / "loipen/generator/static/bilder"
ABLAGE = Path("/tmp/landschaft")
ZOOM_NAH, ZOOM_FERN, FERN_KM, FERN_M = 13, 11, 60, 70_000
UEBERHOEHT = 1.25
WALD, ORT, WASSER = 10, 50, 80  # Klassen von WorldCover


class Bild(NamedTuple):
    gebiet: str
    richtung: int  # Blick in Grad, 0 ist Norden
    abstand: int  # m bis zur Mitte der Loipen
    hoehe: int  # m ueber der Mitte
    ziel: int = 200  # m ueber der Mitte, dorthin schaut die Kamera
    winkel: int = 56
    mitte: float = 0.5  # Mitte des Hochformats fuers Handy, Anteil der Bildbreite
    nacht: bool = False
    km: int = 14


BILDER = {name: Bild(**b) for name, b in yaml.safe_load(LISTE.read_text(encoding="utf-8")).items()}


class Farben(NamedTuple):
    himmel: tuple  # oben, Mitte, Horizont
    schnee: tuple
    baum: tuple
    eis: tuple
    haus: tuple
    fels: tuple
    sonne: tuple
    schatten: tuple
    dunst: float


TAG = Farben(((.36, .64, .86), (.70, .86, .955), (.985, .955, .895)), (.97, .98, 1.), (.16, .32, .40), (.55, .74, .86),
             (.42, .36, .36), (.46, .55, .64), (.94, .84, .68), (.44, .585, .75), .45)
NACHT = Farben(((.02, .07, .13), (.05, .16, .25), (.14, .34, .44)), (.86, .93, 1.), (.07, .13, .18), (.3, .5, .62),
               (.3, .25, .2), (.3, .38, .46), (.20, .33, .44), (.055, .125, .20), .3)
LOIPE = np.array((10, 111, 165)) / 255


# --- Daten holen -------------------------------------------------------------------------------------------------------

def _hole(url: str, datei: Path) -> Path:
    if not datei.exists():
        datei.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=60) as antwort:
            datei.write_bytes(antwort.read())
    return datei


def mercator(lat, lon, zoom: int):
    """Bildpunkte im Web-Mercator-Raster der Zoomstufe."""
    n = 256 * 2 ** zoom
    return (np.asarray(lon) + 180) / 360 * n, (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * n


def _kachel(zoom: int, x: int, y: int) -> np.ndarray:
    datei = _hole(f"{KACHELN}/{zoom}/{x}/{y}.png", ABLAGE / f"h_{zoom}_{x}_{y}.png")
    a = np.asarray(Image.open(datei).convert("RGB")).astype("f4")
    return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768


def hoehen(lat: float, lon: float, km: float, zoom: int):
    """Quadrat um den Punkt: Hoehen in m, Meter je Bildpunkt, linke obere Ecke im Mercator-Raster."""
    m = 40075016.7 * math.cos(math.radians(lat)) / (256 * 2 ** zoom)
    cx, cy = mercator(lat, lon, zoom)
    r = km * 500 / m
    x0, x1, y0, y1 = int(cx - r), int(cx + r), int(cy - r), int(cy + r)
    liste = [(a, b) for a in range(x0 // 256, x1 // 256 + 1) for b in range(y0 // 256, y1 // 256 + 1)]
    aus = np.zeros(((y1 // 256 - y0 // 256 + 1) * 256, (x1 // 256 - x0 // 256 + 1) * 256), "f4")
    with cf.ThreadPoolExecutor(16) as pool:
        for (a, b), t in zip(liste, pool.map(lambda q: _kachel(zoom, *q), liste)):
            i, j = (b - y0 // 256) * 256, (a - x0 // 256) * 256
            aus[i:i + 256, j:j + 256] = t
    i, j = y0 % 256, x0 % 256
    aus = aus[i:i + y1 - y0, j:j + x1 - x0]
    glatt = nd.median_filter(aus, 5)  # einzelne falsche Hoehen in den Kacheln wuerden als Nadeln in den Himmel ragen
    return np.where(abs(aus - glatt) > 200, glatt, aus), m, x0, y0


def bedeckung(zoom: int, x0: int, y0: int, h: int, w: int) -> np.ndarray:
    """Landbedeckung von WorldCover auf dem Raster der Hoehen."""
    n = 256 * 2 ** zoom
    res, rand = 40075016.68557849 / n, 20037508.342789244
    transform = from_origin(x0 * res - rand, rand - y0 * res, res, res)
    laengen = [x / n * 360 - 180 for x in (x0, x0 + w)]
    breiten = [math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n)))) for y in (y0 + h, y0)]
    aus = np.zeros((h, w), "u1")
    for la in range(int(breiten[0] // 3 * 3), int(breiten[1] // 3 * 3) + 1, 3):
        for lo in range(int(laengen[0] // 3 * 3), int(laengen[1] // 3 * 3) + 1, 3):
            url = f"/vsicurl/{WORLDCOVER}N{la:02d}E{lo:03d}_Map.tif"
            with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"), rasterio.open(url) as src, \
                    WarpedVRT(src, crs="EPSG:3857", transform=transform, width=w, height=h,
                              resampling=Resampling.nearest) as v:
                a = v.read(1)
                aus = np.where(a > 0, a, aus)
    return aus


def _an_spruengen_trennen(linien: list) -> list:
    """Manche Verlaeufe haengen Teilstuecke mit einem langen geraden Strich aneinander. Der Strich faellt weg."""
    aus = []
    for q in linien:
        a = np.array(q)
        if len(a) < 2:
            continue
        d = np.hypot(np.diff(a[:, 0]) * 111000, np.diff(a[:, 1]) * 75500)
        aus += [t for t in np.split(a, np.flatnonzero(d > max(160, 6 * np.median(d))) + 1) if len(t) > 2]
    return aus


def loipen(gebiet: str) -> tuple[dict, list, list]:
    """(Gebiet, alle Verlaeufe, Verlaeufe der Nachtloipen) von der Live-Seite."""
    with urllib.request.urlopen(LIVE + "daten.json", timeout=60) as antwort:  # immer frisch, der Rest hat Inhalts-Hashes
        index = json.load(antwort)
    for r in index["regionen"]:
        region = json.loads(_hole(LIVE + r["datei"], ABLAGE / r["datei"]).read_text(encoding="utf-8"))
        for g in region["gebiete"]:
            if g["slug"] != gebiet:
                continue
            verlauf = json.loads(_hole(LIVE + r["strecken"], ABLAGE / r["strecken"]).read_text(encoding="utf-8"))
            alle, nacht = [], []
            for l in g["loipen"]:
                q = verlauf.get(str(l["id"]))
                if q:
                    teile = _an_spruengen_trennen(q if isinstance(q[0][0], list) else [q])
                    alle += teile
                    nacht += teile if _beleuchtet(l) else []
            return g, alle, nacht
    raise SystemExit(f"Gebiet {gebiet} gibt es auf der Live-Seite nicht")


# --- Rechenkern ---------------------------------------------------------------------------------------------------------

@njit(fastmath=True)
def _bilinear(H, x, y):
    h, w = H.shape
    x = min(max(x, 0.), w - 1.001)
    y = min(max(y, 0.), h - 1.001)
    i, j = int(x), int(y)
    a, b = x - i, y - j
    return (H[j, i] * (1 - a) + H[j, i + 1] * a) * (1 - b) + (H[j + 1, i] * (1 - a) + H[j + 1, i + 1] * a) * b


@njit(parallel=True, fastmath=True)
def _schattenkarte(H, m, sx, sy, sz, hoechster):
    """1 in der Sonne, 0 im Schatten, dazwischen weicher Rand."""
    h, w = H.shape
    aus = np.ones((h, w), np.float32)
    l = math.hypot(sx, sy)
    ux, uy, steigung = sx / l, sy / l, sz / l
    for j in prange(h):
        for i in range(w):
            z0, s, d = H[j, i] + .5, 1., 1.5
            while d < 900:
                z = z0 + d * m * steigung
                x, y = i + ux * d, j + uy * d
                if z > hoechster or x < 0 or y < 0 or x > w - 2 or y > h - 2:
                    break
                s = min(s, (z - H[int(y), int(x)]) / (d * m) * 14. + .5)
                if s <= 0:
                    s = 0.
                    break
                d = d * 1.045 + .6
            aus[j, i] = s
    return aus


@njit(parallel=True, fastmath=True)
def _strahlen(H, m, hoechster, F, fm, fox, foy, cam, R, U, V, brenn, breite, hoehe, achse):
    """Je Bildpunkt Entfernung, Treffer (0 Himmel, 1 nahes Raster, 2 fernes Raster) und Ort."""
    aus = np.zeros((hoehe, breite, 5), np.float32)
    h, w = H.shape
    fh, fw = F.shape
    for py in prange(hoehe):
        for px in range(breite):
            a, b = (px + .5 - breite / 2) / brenn, (achse - py - .5) / brenn
            dx, dy, dz = V[0] + a * R[0] + b * U[0], V[1] + a * R[1] + b * U[1], V[2] + a * R[2] + b * U[2]
            n = math.sqrt(dx * dx + dy * dy + dz * dz)
            dx, dy, dz = dx / n, dy / n, dz / n
            t = max(1., (hoechster - cam[2]) / dz) if cam[2] > hoechster and dz < 0 else 1.
            vorher, treffer = t, 0
            while t < FERN_M:
                x, y, z = cam[0] + t * dx, cam[1] + t * dy, cam[2] + t * dz
                if z > hoechster + 5 and dz >= 0:
                    break
                gx, gy = x / m, y / m
                if 2 < gx < w - 3 and 2 < gy < h - 3:
                    g, art, schritt = _bilinear(H, gx, gy), 1, m * .42
                else:
                    ax, ay = (x - fox) / fm, (y - foy) / fm
                    innen = 1 <= ax <= fw - 2 and 1 <= ay <= fh - 2
                    g, art, schritt = _bilinear(F, ax, ay) if innen else -1e9, 2, fm * .24
                if z < g:
                    treffer = art
                    break
                vorher = t
                t += max(schritt, t * .0006, (z - g) * .35)
            if not treffer:
                continue
            for _ in range(7):  # Treffpunkt einkreisen
                q = (vorher + t) / 2
                x, y, z = cam[0] + q * dx, cam[1] + q * dy, cam[2] + q * dz
                g = _bilinear(H, x / m, y / m) if treffer == 1 else _bilinear(F, (x - fox) / fm, (y - foy) / fm)
                if z < g:
                    t = q
                else:
                    vorher = q
            aus[py, px, 0], aus[py, px, 1] = t, treffer
            aus[py, px, 2], aus[py, px, 3], aus[py, px, 4] = cam[0] + t * dx, cam[1] + t * dy, cam[2] + t * dz
    return aus


@njit(parallel=True, fastmath=True)
def _baeume(wald, m, hoch):
    """Hoehe der Baeume je Rasterpunkt: Kegel auf einem versetzten 6-m-Raster."""
    h, w = wald.shape
    aus = np.zeros((h, w), np.float32)
    c = 6.2 / m
    for j in prange(h):
        for i in range(w):
            if wald[j, i] < .02:
                continue
            gx, gy, hoechste = int(i / c), int(j / c), 0.
            for a in range(gx - 1, gx + 2):
                for b in range(gy - 1, gy + 2):
                    q = (a * 73856093) ^ (b * 19349663) ^ 7
                    r1 = ((q * 1103515245 + 12345) & 0x7fffffff) / 2147483648.
                    r2 = ((q * 214013 + 2531011) & 0x7fffffff) / 2147483648.
                    r3 = ((q * 69069 + 1) & 0x7fffffff) / 2147483648.
                    x, y = (a + .15 + .7 * r1) * c, (b + .15 + .7 * r2) * c
                    if r3 > wald[min(max(int(y), 0), h - 1), min(max(int(x), 0), w - 1)]:
                        continue
                    v = hoch * (.6 + .6 * r2) * (1 - math.hypot(i - x, j - y) * m / (2.6 + 1.6 * r1))
                    hoechste = max(hoechste, v)
            aus[j, i] = hoechste
    return aus


def _normalen(H, m) -> np.ndarray:
    gy, gx = np.gradient(H, m)
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1).astype("f4")
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def _misch(a, b, k):
    k = np.asarray(k)[..., None]
    return a * (1 - k) + np.asarray(b, "f4") * k


# --- Landschaft ---------------------------------------------------------------------------------------------------------

class Tal:
    """Gelaende um die Loipen eines Gebiets. x zeigt nach Osten, y nach Sueden, alles in Metern."""

    def __init__(self, gebiet: str, nacht: bool, km: int):
        self.gebiet, alle, leuchtend = loipen(gebiet)
        fuer_mitte = leuchtend if nacht else alle
        self.lat, self.lon = (np.median(np.concatenate(fuer_mitte), 0) if fuer_mitte
                              else (self.gebiet["lat"], self.gebiet["lon"]))
        self.fein = 4 if km < 15 else 3  # nahes Raster feiner als die Kacheln, damit Baeume Platz haben
        H, m, self.x0, self.y0 = hoehen(self.lat, self.lon, km, ZOOM_NAH)
        klasse = bedeckung(ZOOM_NAH, self.x0, self.y0, *H.shape)
        self.m = m / self.fein
        gross = lambda a, ordnung=1: nd.zoom(a.astype("f4"), self.fein, order=ordnung).astype("f4")
        self.boden = float(H.min())
        self.H = (gross(nd.gaussian_filter(H, .7), 3) - self.boden) * UEBERHOEHT
        self.see = gross(klasse == WASSER)
        self.d_loipe, self.d_licht = self._abstand(alle), self._abstand(leuchtend)
        wald = gross(nd.gaussian_filter((klasse == WALD).astype("f4"), .6))
        wald[(self.d_loipe < 22) | (self.see > .3)] = 0  # Schneise fuer die Loipe
        self.baum = _baeume(np.clip(wald, 0, 1), self.m, 19. * UEBERHOEHT ** .5)
        self.haus = self._haeuser(gross(klasse == ORT))

        fern, self.fm, fx0, fy0 = hoehen(self.lat, self.lon, FERN_KM, ZOOM_FERN)
        self.F = ((fern - self.boden) * UEBERHOEHT).astype("f4")
        faktor = 2 ** (ZOOM_NAH - ZOOM_FERN)
        self.fox, self.foy = ((a * faktor - b) * self.fein * self.m for a, b in ((fx0, self.x0), (fy0, self.y0)))
        self.S = self._rand_anpassen((self.H + np.maximum(self.baum, self.haus)).astype("f4"))
        self.N, self.FN = _normalen(nd.gaussian_filter(self.S, .6), self.m), _normalen(self.F, self.fm)
        self.hell = np.clip(.5 + (self.S - nd.gaussian_filter(self.S, 14 / self.m)) / 26, 0, 1).astype("f4")
        self.breite = self.S.shape[1] * self.m
        x, y = mercator(self.lat, self.lon, ZOOM_NAH)
        self.mx, self.my = (x - self.x0) * self.fein * self.m, (y - self.y0) * self.fein * self.m
        self._schatten = (None, None)

    def _abstand(self, linien: list) -> np.ndarray:
        """Meter bis zur naechsten Loipe."""
        h, w = self.H.shape
        if not linien:
            return np.full((h, w), 1e6, "f4")
        im = Image.new("1", (w, h), 1)
        stift = ImageDraw.Draw(im)
        for a in linien:
            x, y = mercator(a[:, 0], a[:, 1], ZOOM_NAH)
            stift.line([(p, q) for p, q in zip((x - self.x0) * self.fein, (y - self.y0) * self.fein)], fill=0, width=1)
        return nd.distance_transform_edt(np.asarray(im)).astype("f4") * self.m

    def _haeuser(self, ort: np.ndarray) -> np.ndarray:
        """In bebauten Flaechen steht je 900 m² ein Klotz. Das ist Andeutung, kein Stadtplan."""
        zufall, aus = np.random.default_rng(1), np.zeros_like(ort)
        Y, X = np.nonzero((ort > .6) & (self.d_loipe > 25))
        for i in zufall.choice(len(X), int(len(X) * self.m ** 2 / 900), replace=False) if len(X) else []:
            r = max(1, int(zufall.uniform(4, 7) / self.m))
            aus[max(0, Y[i] - r):Y[i] + r, max(0, X[i] - r):X[i] + int(r * 1.5)] = zufall.uniform(7, 12)
        return aus

    def _rand_anpassen(self, S: np.ndarray) -> np.ndarray:
        """Am Rand geht das nahe Raster in das ferne ueber, sonst steht dort eine Wand."""
        h, w = S.shape
        y, x = np.arange(h, dtype="f4") * self.m, np.arange(w, dtype="f4") * self.m
        rand = np.clip(np.minimum(np.minimum(y, y[-1] - y)[:, None], np.minimum(x, x[-1] - x)[None]) / 500, 0, 1)
        for teil in np.array_split(np.arange(h), 12):
            Y, X = np.meshgrid((y[teil] - self.foy) / self.fm, (x - self.fox) / self.fm, indexing="ij")
            fern = nd.map_coordinates(self.F, [Y, X], order=1)
            S[teil] = S[teil] * rand[teil] + fern * (1 - rand[teil])
        return S

    def hoehe(self, x: float, y: float) -> float:
        return float(_bilinear(self.H, x / self.m, y / self.m))

    def bild(self, b: Bild, breite: int, hoehe: int, fein: int = 1, himmel: int = 0) -> Image.Image:
        """fein=2 rechnet vier Strahlen je Bildpunkt. himmel: so viele Zeilen Himmel kommen oben dazu."""
        W, Hh = breite * fein, (hoehe + himmel) * fein
        achse = (himmel + hoehe / 2) * fein  # Bildzeile, auf die die Kamera schaut
        hoehe += himmel
        f = NACHT if b.nacht else TAG
        a = math.radians(b.richtung)
        x = min(max(self.mx - math.sin(a) * b.abstand, 200), self.breite - 200)
        y = min(max(self.my + math.cos(a) * b.abstand, 200), self.breite - 200)
        mitte = self.hoehe(self.mx, self.my)
        cam = np.array([x, y, max(mitte + b.hoehe, self.hoehe(x, y) + 160)])
        V = np.array([self.mx, self.my, mitte + b.ziel]) - cam
        V /= np.linalg.norm(V)
        R = np.array([-V[1], V[0], 0]) / math.hypot(V[0], V[1])
        U = np.cross(R, V)
        U = U if U[2] > 0 else -U
        brenn = W / 2 / math.tan(math.radians(b.winkel / 2))

        az, el = math.radians(b.richtung - 72), math.radians(25)  # Sonne oder Mond von schraeg hinten links
        S = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)])
        if self._schatten[0] != b.richtung:
            self._schatten = (b.richtung, _schattenkarte(self.S, self.m, *S, float(self.S.max())))
        B = _strahlen(self.S, self.m, float(max(self.S.max(), self.F.max())), self.F, self.fm, self.fox, self.foy, cam, R, U, V,
                      brenn, W, Hh, achse)
        t, art, z = B[..., 0], B[..., 1], B[..., 4]

        winkel = np.arctan((achse - np.arange(Hh) - .5) / brenn + V[2] / math.hypot(V[0], V[1]))
        k = np.repeat(np.clip(winkel / .42, 0, 1)[:, None], W, 1)
        himmel = _misch(_misch(np.broadcast_to(np.array(f.himmel[2], "f4"), (Hh, W, 3)), f.himmel[1],
                               np.clip(k * 2.4, 0, 1)), f.himmel[0], np.clip(k * 1.5 - .35, 0, 1))
        horizont = himmel[int(np.argmin(abs(winkel - .02)))][None]
        if b.nacht:
            himmel = himmel + self._sterne(W, Hh, fein) * k[..., None] ** .5

        farbe = np.zeros((Hh, W, 3), "f4")
        nah, fern = art == 1, art == 2
        farbe[nah] = self._nah(B[nah], f, S, brenn, fein, b.nacht)
        farbe[fern] = self._fern(B[fern], f, S)

        dunst = (1 - np.exp(-(t / 26000) ** 1.15)) * np.clip(1.15 - z / 9000, .4, 1)
        im_tal = np.exp(-np.clip(z, 0, None) / 260) * (1 - np.exp(-t / 9000)) * f.dunst
        dunst = (1 - (1 - dunst) * (1 - im_tal))[..., None]
        farbe = np.where((art > 0)[..., None], farbe * (1 - dunst) + horizont * dunst, himmel)
        if b.nacht:
            farbe = self._lichthof(1 - np.exp(-farbe * 1.15), fein)
        else:
            farbe = np.where(farbe > .8, .8 + .2 * np.tanh((farbe - .8) / .2), farbe)
        im = Image.fromarray((np.clip(farbe, 0, 1) * 255).astype("u1"))
        return im.resize((breite, hoehe), Image.LANCZOS) if fein > 1 else im

    def _nah(self, B, f: Farben, S, brenn: float, fein: int, nacht: bool) -> np.ndarray:
        t = B[:, 0]
        ort = [B[:, 3] / self.m, B[:, 2] / self.m]
        lies = lambda A: nd.map_coordinates(A, ort, order=1, mode="nearest")
        N = np.stack([lies(self.N[..., i]) for i in range(3)], -1)
        baum, haus = lies(self.baum), lies(self.haus)
        ast = np.clip(baum / 3, 0, 1)
        schnee_auf_ast = np.clip((baum - 3) / 11, 0, 1) * np.clip((N[:, 2] - .12) * 3, 0, 1)
        eigen = np.broadcast_to(np.array(f.schnee, "f4"), (len(t), 3))
        eigen = _misch(eigen, f.baum, ast * (1 - .62 * schnee_auf_ast))
        eigen = _misch(eigen, f.eis, np.clip(lies(self.see) * 2 - .5, 0, 1) * .85)
        eigen = _misch(eigen, f.haus, (haus > 1) * (N[:, 2] < .8) * .8)
        sonne = np.clip(N @ S, 0, 1) * np.clip(lies(self._schatten[1]), 0, 1)
        licht = sonne[:, None] * np.array(f.sonne, "f4")
        licht = licht + (.35 + .65 * lies(self.hell))[:, None] * np.array(f.schatten, "f4") * (.62 + .38 * N[:, 2:3])
        farbe = eigen * licht
        # Loipe: am Boden 7 m breit, im Bild aber nie duenner als gut 3 Punkte
        halb, kante = np.maximum(3.5, 1.7 * fein * t / brenn), t / brenn * 1.1 * fein + .01
        spur = lambda d: np.clip((halb - d) / kante + .5, 0, 1)
        if not nacht:
            return _misch(farbe, LOIPE, spur(lies(self.d_loipe)) * .96)
        d = lies(self.d_licht)
        lampe, schein = spur(d), np.exp(-(d / 30) ** 2) * .95 + np.exp(-d / 85) * .42
        farbe = _misch(farbe, (.16, .42, .55), spur(lies(self.d_loipe)) * .75 * (1 - lampe))
        farbe = farbe + eigen * schein[:, None] * np.array([1.25, .66, .22]) * (1 - .55 * ast[:, None])
        return farbe + lampe[:, None] * np.array([1.9, 1.35, .75])

    def _fern(self, B, f: Farben, S) -> np.ndarray:
        ort = [(B[:, 3] - self.foy) / self.fm, (B[:, 2] - self.fox) / self.fm]
        N = np.stack([nd.map_coordinates(self.FN[..., i], ort, order=1, mode="nearest") for i in range(3)], -1)
        meter = B[:, 4] / UEBERHOEHT + self.boden
        wald = np.clip((1750 - meter) / 250, 0, 1) * np.clip(1.6 - (1 - N[:, 2]) * 1.5, 0, 1) * .62  # bis zur Waldgrenze
        eigen = _misch(np.broadcast_to(np.array(f.schnee, "f4"), (len(B), 3)), f.baum, wald)
        eigen = _misch(eigen, f.fels, np.clip((.72 - N[:, 2]) * 4, 0, .6))
        return eigen * (np.clip(N @ S, 0, 1)[:, None] * np.array(f.sonne, "f4") + np.array(f.schatten, "f4") * .9)

    @staticmethod
    def _sterne(W: int, Hh: int, fein: int) -> np.ndarray:
        zufall, n, feld = np.random.default_rng(4), 1100, np.zeros((Hh, W), "f4")
        feld[(zufall.random(n) ** 1.4 * Hh * .7).astype(int), zufall.integers(2, W - 2, n)] = zufall.random(n) ** 3
        feld = nd.gaussian_filter(feld * 1.5 * fein ** 2, .55 * fein) * 2.2
        return feld[..., None] * np.array([.9, .95, 1.])

    @staticmethod
    def _lichthof(farbe: np.ndarray, fein: int) -> np.ndarray:
        """Helle Stellen strahlen weich in ihre Umgebung (in Viertelgroesse gerechnet)."""
        h, w = farbe.shape[:2]
        hell = np.clip(farbe[::4, ::4] - .62, 0, 1) * np.array([1., .8, .5])
        for radius, staerke in ((5, .55), (22, .8)):
            r = radius * fein / 4
            farbe = farbe + nd.zoom(nd.gaussian_filter(hell, (r, r, 0)), (4, 4, 1), order=1)[:h, :w] * staerke
        return farbe


# --- Ausgabe ------------------------------------------------------------------------------------------------------------

# Querformat fuer den PC, dasselbe klein fuer die Kacheln, Hochformat mit mehr Himmel fuer das Handy (dort steht die
# Ueberschrift)
BREIT, KLEIN, HOCH, MEHR_HIMMEL = (2000, 1100), (1000, 550), (900, 1200), 300


def schreibe(name: str) -> None:
    b = BILDER[name]
    ganz = Tal(b.gebiet, b.nacht, b.km).bild(b, *BREIT, fein=2, himmel=MEHR_HIMMEL)
    im = ganz.crop((0, MEHR_HIMMEL, *ganz.size))
    ZIEL.mkdir(parents=True, exist_ok=True)
    im.save(ZIEL / f"{name}.webp", quality=74, method=6)
    im.resize(KLEIN, Image.LANCZOS).save(ZIEL / f"{name}-klein.webp", quality=72, method=6)
    w = ganz.height * HOCH[0] / HOCH[1]
    links = min(max(b.mitte * BREIT[0] - w / 2, 0), BREIT[0] - w)
    ganz.crop((round(links), 0, round(links + w), ganz.height)).resize(HOCH, Image.LANCZOS).save(
        ZIEL / f"{name}-hoch.webp", quality=72, method=6)
    print(name, flush=True)


def abzug(gebiet: str, nacht: bool) -> None:
    """Acht Blickrichtungen nebeneinander, zum Aussuchen fuer config/landschaften.yaml."""
    tal, blatt = Tal(gebiet, nacht, 14), Image.new("RGB", (1600, 1760))
    for i, richtung in enumerate(range(0, 360, 45)):
        b = Bild(gebiet, richtung, 4000, 800, nacht=nacht)
        blatt.paste(tal.bild(b, 800, 440), (i % 2 * 800, i // 2 * 440))
    datei = ABLAGE / f"abzug-{gebiet}.jpg"
    blatt.save(datei, quality=85)
    print(datei, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Winterlandschaften der Themenseiten berechnen")
    p.add_argument("namen", nargs="+", help="Gebiete für den Abzug oder mit --bild Namen aus config/landschaften.yaml")
    p.add_argument("--bild", action="store_true")
    p.add_argument("--nacht", action="store_true", help="Abzug mit Flutlicht")
    args = p.parse_args()
    for n in args.namen:
        schreibe(n) if args.bild else abzug(n, args.nacht)
