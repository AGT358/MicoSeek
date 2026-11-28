# 🍄 MicoSeek

Orientación micológica basada en datos. MicoSeek cruza **CORINE Land Cover** (hábitat real del terreno) con **Open-Meteo** (lluvia y temperatura de las últimas semanas) para estimar la **probabilidad orientativa** de fructificación de distintas especies de setas en una zona concreta.

> ⚠️ **Aviso importante**: MicoSeek no identifica setas ni garantiza su presencia ni comestibilidad. Los resultados son orientativos y dependen de factores locales no modelizables. Nunca consumas una seta que no hayas identificado presencialmente por un experto.

---

## ✨ Funcionalidades

- **Mapa interactivo** con polígonos reales de CORINE Land Cover coloreados según probabilidad.
- **Selector de ubicación** con búsqueda por nombre (Nominatim) o geolocalización del navegador.
- **Catálogo de 10 especies** con parámetros ecológicos (hábitat, altitud, lluvia, temperatura, heladas).
- **Scoring** que combina:
  - Lluvia acumulada de los últimos 60 días.
  - Lluvia de los últimos 20 días.
  - Número de días con lluvia en los últimos 20 días.
  - Temperatura mínima y máxima media.
  - Heladas fuertes (con tolerancia por especie).
  - Hábitat y altitud.
- **Popups** con el desglose de cada factor por polígono.
- **Resumen** generado por plantilla (con soporte para LLM opcional vía OpenAI).
- **Caché en disco** de las consultas a Open-Meteo (24 h) para evitar bloqueos por límite de peticiones.

---

## 🧱 Arquitectura

MicoSeek/
├── backend/
│ ├── main.py # API FastAPI
│ ├── scoring.py # Motor de puntuación
│ ├── especies.py # Catálogo de especies
│ ├── meteo.py # Open-Meteo + caché
│ ├── geodatos.py # CORINE local
│ ├── habitat.py # Hábitat + altitud
│ ├── ia.py # Resumen LLM (opcional) + plantilla
│ ├── requirements.txt
│ └── datos/ # CORINE (no incluido en el repo)
│ └── CLC2018_GPKG/CLC2018_ES.gpkg
├── frontend/
│ ├── index.html
│ ├── style.css
│ └── app.js
├── .gitignore
└── README.md


---

## 📋 Requisitos

- **Python 3.10+**
- **CORINE Land Cover 2018** (GPKG, ~3 GB) desde el [Centro de Descargas del CNIG](https://centrodedescargas.cnig.es/CentroDescargas/corine-land-cover). Colocarlo en `backend/datos/CLC2018_GPKG/CLC2018_ES.gpkg`.
- Conexión a internet para Open-Meteo y Nominatim.

---

## 🚀 Instalación

```bash
git clone https://github.com/AGT358/MicoSeek.git
cd MicoSeek
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r backend/requirements.txt

Descargar CORINE y colocarlo en backend/datos/CLC2018_GPKG/CLC2018_ES.gpkg.
Opcional (OpenAI): crear .env en la raíz con OPENAI_API_KEY=sk-.... Sin clave, se usa el resumen por plantilla.

