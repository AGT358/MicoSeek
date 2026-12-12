"""
Consulta a la API REST del IGME (oneGeology) para obtener el tipo de suelo.
Usa el endpoint identify, que devuelve JSON con la litología.
"""
import httpx
from pathlib import Path
import json
import time

IGME_REST_URL = "https://mapas.igme.es/gis/rest/services/oneGeology/IGME_EN_Geology/MapServer/identify"
IGME_LAYER = "all:1"  # capa 1 = ESP IGME 1:1M Lithology

CACHE_DIR = Path(__file__).parent / "cache_geologia"
CACHE_DIR.mkdir(exist_ok=True)
CACHE_TTL_SEGUNDOS = 7 * 24 * 3600  # 7 días


def _clave_cache(lat: float, lng: float) -> Path:
    paso = 0.1  # antes 0.05; la geología cambia poco en 10 km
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
        print(f"[Geologia] No se pudo escribir cache: {e}")


# def _mapear_litologia(descripcion: str) -> str:
#     """
#     Mapea la descripción litológica del IGME (en inglés) a una categoría simple.
#     Los valores del IGME son términos como 'Limestone', 'Sandstone', 'Granite', etc.
#     """
#     if not descripcion:
#         return "mixto"
#     d = descripcion.lower()
#     # Calizas y rocas carbonatadas
#     if any(p in d for p in ["limestone", "dolostone", "dolomite", "marl", "carbonate", "caliza", "dolomía", "marga"]):
#         return "calizo"
#     # Rocas silíceas
#     if any(p in d for p in ["granite", "slate", "schist", "quartzite", "sandstone", "gneiss", "granito", "pizarra", "esquisto", "cuarcita", "arenisca"]):
#         return "siliceo"
#     return "mixto"

def _mapear_litologia(descripcion: str) -> str:
    """
    Mapea la descripción litológica del IGME (en inglés) a una categoría simple.
    Los valores del IGME son términos como 'Limestone', 'Sandstone', 'Granite', etc.
    """
    if not descripcion:
        return "mixto"
    d = descripcion.lower()

    # Calizas y rocas carbonatadas
    if any(p in d for p in [
        "limestone", "dolostone", "dolomite", "marl", "carbonate",
        "caliza", "dolomía", "marga", "calcareous", "chalk", "creta",
    ]):
        return "calizo"

    # Rocas silíceas (ígneas, metamórficas y sedimentarias ricas en sílice)
    if any(p in d for p in [
        # Ígneas / plutónicas
        "granite", "granito", "granodiorite", "granodiorita",
        "rhyolite", "riolita", "basalt", "basalto", "andesite", "andesita",
        "volcanic", "volcánica", "igneous", "ígnea", "plutonic", "plutónica",
        # Metamórficas
        "slate", "pizarra", "schist", "esquisto", "gneiss", "neis",
        "quartzite", "cuarcita", "metamorphic", "metamórfica",
        # Sedimentarias silíceas
        "sandstone", "arenisca", "shale", "lutita", "clay", "arcilla",
        "conglomerate", "conglomerado", "greywacke", "grauvaca",
    ]):
        return "siliceo"

    return "mixto"

async def obtener_geologia(lat: float, lng: float):
    """
    Devuelve el tipo de suelo ('calizo', 'siliceo', 'mixto' o None si falla).
    Usa la API REST del IGME (endpoint identify).
    """
    cache_path = _clave_cache(lat, lng)
    cacheado = _leer_cache(cache_path)
    if cacheado is not None:
        return cacheado.get("tipo")

    params = {
        "geometry": f"{lng},{lat}",
        "geometryType": "esriGeometryPoint",
        "sr": "4326",
        "layers": IGME_LAYER,
        "tolerance": "2",
        "mapExtent": f"{lng - 0.5},{lat - 0.5},{lng + 0.5},{lat + 0.5}",
        "imageDisplay": "600,400,96",
        "returnGeometry": "false",
        "f": "json",
    }

    try:
        async with httpx.AsyncClient(timeout=8) as client:
            r = await client.get(IGME_REST_URL, params=params)
            if r.status_code != 200:
                print(f"[Geologia] HTTP {r.status_code} para ({lat:.3f},{lng:.3f})")
                return None
            data = r.json()
            results = data.get("results", [])
            if not results:
                print(f"[Geologia] Sin resultados para ({lat:.3f},{lng:.3f})")
                return "mixto"
            attrs = results[0].get("attributes", {})
            descripcion = attrs.get("Lithology") or attrs.get("LITHOLOGY") or ""
            tipo = _mapear_litologia(descripcion)
            _escribir_cache(cache_path, {"tipo": tipo, "descripcion": descripcion})
            return tipo
    except Exception as e:
        print(f"[Geologia] Error para ({lat:.3f},{lng:.3f}): {e}")
        return None