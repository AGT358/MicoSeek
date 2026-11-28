"""
Cálculo de la orientación de ladera (aspect) a partir de elevaciones.
Usa la API de elevación de Open-Meteo (90 m de resolución).
"""
import httpx
import math
from pathlib import Path
import json
import time

ELEVATION_API = "https://api.open-meteo.com/v1/elevation"

CACHE_DIR = Path(__file__).parent / "cache_orientacion"
CACHE_DIR.mkdir(exist_ok=True)
CACHE_TTL_SEGUNDOS = 7 * 24 * 3600  # 7 días (la orientación no cambia)


def _clave_cache(lat: float, lng: float) -> Path:
    paso = 0.1
    lat_r = round(lat / paso) * paso
    lng_r = round(lng / paso) * paso
    nombre = f"{lat_r:+.3f}_{lng_r:+.3f}.json".replace("+", "p").replace("-", "m")
    return CACHE_DIR / nombre


def _leer_cache(path: Path):
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if time.time() - data.get("_ts", 0) > CACHE_TTL_SEGUNDOS:
            return None
        return data
    except Exception:
        return None


def _escribir_cache(path: Path, datos: dict) -> None:
    try:
        datos["_ts"] = time.time()
        path.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    except Exception as e:
        print(f"[Orientacion] No se pudo escribir cache: {e}")


def _calcular_orientacion(z: list[float], dx: float = 100.0) -> float | None:
    """
    Fórmula de Horn para calcular la orientación a partir de 9 elevaciones.
    z: [a,b,c,d,e,f,g,h,i] en orden:
       a b c
       d e f
       g h i
    dx: distancia entre celdas en metros (100 m ≈ resolución del DEM de 90 m)
    Devuelve orientación en grados (0=N, 90=E, 180=S, 270=O) o None si es plano.
    """
    if len(z) != 9 or any(v is None for v in z):
        return None

    a, b, c, d, e, f, g, h, i = z

    dzdx = ((c + 2*f + i) - (a + 2*d + g)) / (8 * dx)
    dzdy = ((g + 2*h + i) - (a + 2*b + c)) / (8 * dx)

    if dzdx == 0 and dzdy == 0:
        return None  # plano

    aspect_rad = math.atan2(dzdy, -dzdx)
    aspect_deg = math.degrees(aspect_rad)

    # Normalizar a 0-360 (regla ArcGIS/GDAL)
    if aspect_deg < 0:
        aspect_deg = 90.0 - aspect_deg
    elif aspect_deg > 90:
        aspect_deg = 360.0 - aspect_deg + 90.0

    return aspect_deg % 360


def _categorizar_orientacion(deg: float | None) -> str:
    if deg is None:
        return "plano"
    if deg >= 315 or deg < 45:
        return "umbría"   # norte
    if 45 <= deg < 135:
        return "este"
    if 135 <= deg < 225:
        return "solana"   # sur
    return "oeste"


async def obtener_orientacion(lat: float, lng: float) -> str | None:
    cache_path = _clave_cache(lat, lng)
    cacheado = _leer_cache(cache_path)
    if cacheado is not None:
        return cacheado.get("orientacion")

    # Cuadrícula 3x3 de ~100 m alrededor del punto
    delta = 0.0009
    lats = []
    lngs = []
    for dlat in (-delta, 0, delta):
        for dlng in (-delta, 0, delta):
            lats.append(f"{lat + dlat:.6f}")
            lngs.append(f"{lng + dlng:.6f}")

    # Pedimos las 9 elevaciones en UNA SOLA petición
    params = {
        "latitude": ",".join(lats),
        "longitude": ",".join(lngs),
    }

    try:
        async with httpx.AsyncClient(timeout=1) as client:
            r = await client.get(ELEVATION_API, params=params)
            if r.status_code != 200:
                return None
            data = r.json()
            elevs = data.get("elevation", [])
            if len(elevs) != 9:
                return None

            deg = _calcular_orientacion(elevs)
            categoria = _categorizar_orientacion(deg)
            _escribir_cache(cache_path, {"orientacion": categoria, "grados": deg, "elevaciones": elevs})
            return categoria
    except Exception as e:
        print(f"[Orientacion] Error para ({lat:.3f},{lng:.3f}): {e}")
        return None