# OILTRACE — Maritime Oil Spill Detection, Drift Modeling & AIS Attribution System

> **PS 26143** · Full-stack forensic investigation platform combining Sentinel-1 SAR oil slick segmentation, 2D Lagrangian drift hindcast/forecast modeling, and spatio-temporal AIS vessel attribution.

---

## Architecture Overview

```text
oil-spill/
├── backend/
│   ├── main.py                              # FastAPI entrypoint, CORS, /api/health, static dist serving
│   ├── core/config.py                       # Paths, physics defaults, attribution weights, env config
│   ├── api/
│   │   ├── routes_module_0.py               # /api/v1/cases/* (manifests, validation, AIS, env, Folium map)
│   │   ├── routes_module_a.py               # /api/v1/detection/* (models, run, mask-image, polygons, summary)
│   │   ├── routes_module_b.py               # /api/v1/drift/* (hindcast, forecast, origin-window, trajectories)
│   │   └── routes_module_c.py               # /api/v1/attribution/* (run, suspects, forensic report)
│   ├── modules/
│   │   ├── module_0_data/                   # Case manager, compatibility validator, SQLite/PostGIS AIS DB,
│   │   │                                    # environmental loader, synthetic seeder, real-data ingestor, Folium map
│   │   ├── module_a_detection/              # SAR speckle filters (Lee/Frost/Median), U-Net & Hybrid detectors,
│   │   │                                    # pluggable model registry, morphometric characterizer, training script
│   │   ├── module_b_drift/                  # Euler-Maruyama Lagrangian particle engine, backward hindcaster, forecaster
│   │   └── module_c_attribution/            # Spatio-temporal candidate filter, 5-factor scorer, dossier builder
│   └── tests/                               # Unit, API, and multi-scenario E2E benchmark tests
├── frontend/                                # React 19 + Vite 8 investigation console
│   ├── src/App.jsx                          # Case state orchestration & auto-run pipeline
│   ├── src/services/api.js                  # REST client for /api/v1
│   ├── src/components/                      # Sidebar, TopHeader, FoliumMap, LeafletMap, Navbar, PipelineStepper
│   └── src/views/                           # Dashboard, Workspace, Detection, Drift, Attribution, Dossier, SystemStatus
├── data/
│   ├── cases/                               # Seeded & real-world case artifacts (SAR, ocean, wind, AIS, hindcast, results)
│   └── spatial_ais.db                       # SQLite spatial AIS database
├── models/checkpoints/sar_unet_best.pt      # Trained PyTorch SAR U-Net checkpoint
├── notebooks/train_sar_unet_colab.ipynb     # Google Colab training notebook for SAR U-Net
└── stitch_screens/                          # UI design reference screens
```

---

## Investigation Pipeline

1. **Module 0 — Data Preparation & Pre-Flight Validation**
   - Manages structured case repositories under `data/cases/<CASE_ID>/` (`sar/`, `ocean/`, `wind/`, `ais/`, `hindcast/`, `results/`, `manifest.json`).
   - Validates SAR metadata, ocean current spatial coverage, surface wind fields, and AIS track availability (`POST /api/v1/cases/{case_id}/validate`).
   - Indexes AIS positions in SQLite (`data/spatial_ais.db`) for bounding-box + Haversine spatio-temporal queries and provides a production PostgreSQL/PostGIS DDL (`GET /api/v1/cases/system/postgis-schema`).
   - Generates interactive dark nautical maps server-side with Python Folium (`GET /api/v1/cases/{case_id}/map/html`).

2. **Module A — SAR Spill Detection & Characterization**
   - Preprocesses calibrated backscatter arrays (`sar_intensity_db.npy`) using **Enhanced Lee**, **Frost exponential damping**, or **Median** speckle reduction filters and `[0, 1]` normalization.
   - Runs pluggable segmentation models via `ModelRegistry`:
     - `unet_sar_v1`: PyTorch `SARUNet` with physics-informed backscatter calibration.
     - `hybrid_texture_v1`: Classical OpenCV adaptive Otsu + local texture detector.
   - Extracts GeoJSON slick polygons (`spill_polygons.geojson`), area, perimeter, elongation, circularity, and empirical weathering age estimates (`results/detection_summary.json`), plus a colorized multi-class mask (`sar/segmented_mask.png`).

3. **Module B — 2D Lagrangian Drift Hindcast & Forecast**
   - Integrates surface ocean currents plus `3%` 10m wind leeway (`DEFAULT_WINDAGE_FACTOR = 0.03`) and Gaussian horizontal turbulent diffusion (`DEFAULT_DIFFUSION_COEFF = 10.0` m²/s).
   - **Backward Hindcast** traces particles back from the SAR observation epoch to reconstruct `hindcast/origin_window.json` (origin centroid, temporal release window, search radius, net drift distance, convergence %, and spread radius).
   - **Forward Forecast** projects future slick dispersion and trajectories (`hindcast/forecast_trajectories.json`).

4. **Module C — Spatio-Temporal AIS Attribution & Forensic Dossier**
   - Retrieves candidate vessels intersecting the hindcast origin space-time envelope, including "dark vessels" whose AIS transmission gaps span the release window.
   - Scores each candidate across 5 weighted dimensions:
     - **Origin Proximity** (`35%`)
     - **Trajectory Alignment** (`20%`)
     - **Speed Drop / Loitering Anomaly** (`20%`)
     - **AIS Transponder Silence / Gap** (`15%`)
     - **Vessel Type Hydrocarbon Risk** (`10%`)
   - Outputs `results/suspect_ranking.json` and `results/investigation_report.json` with forensic timeline events and JSON/printable dossier export in the UI.

---

## Seeded & Real-World Cases

| Case ID | Scenario | Focus |
| :--- | :--- | :--- |
| `CASE-001_MUMBAI_OFFSHORE` | Mumbai Offshore Crude Spill | Ground-truth suspect recovery (`MT Ocean Phantom`, MMSI `538009871`) with speed drop + AIS dark gap |
| `CASE-002_SINGAPORE_STRAIT` | Singapore Strait Traffic Corridor | Busy shipping lane suspect differentiation |
| `CASE-003_PERSIAN_GULF` | Persian Gulf Weathered Slick | Extended hindcast & 48h forward forecast |
| `CASE-004_GULF_OF_MEXICO_REAL` | Gulf of Mexico Mississippi Canyon Fairway | Open-Meteo marine/wind ingestion + optional local MarineCadastre AIS & Sentinel-1 SAR GeoTIFF/NPY |

---

## Setup & Running Locally

### Prerequisites
- **Python**: `3.13+` with `fastapi`, `uvicorn`, `pydantic-settings`, `numpy`, `scipy`, `pandas`, `opencv-python`, `pillow`, `torch`, `folium`, `starlette`
- **Node.js**: `v22+` and `npm`

### 1. Start the Backend API

Run from the repository root so `backend.main` resolves correctly:

```powershell
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

- Health check: `http://127.0.0.1:8000/api/health`
- Interactive Swagger docs: `http://127.0.0.1:8000/docs`

### 2. Start the Frontend Dev Server

```powershell
cd frontend
npm install
npm run dev
```

- Vite serves the UI at `http://localhost:5173` and proxies `/api` requests to `http://127.0.0.1:8000` (configurable via `VITE_API_PROXY_TARGET` in `frontend/.env`).
- For a single-server production setup, run `npm run build` in `frontend/`; `backend/main.py` automatically serves `frontend/dist` at `/`.

### 3. Optional Environment Variables

- Root `.env` / backend environment:
  - `TOMTOM_API_KEY` (optional; backend Folium maps use free Stadia Alidade Smooth Dark, OpenStreetMap, and Esri Satellite layers).
- `frontend/.env` (see [frontend/.env.example](frontend/.env.example)):
  - `VITE_TOMTOM_API_KEY` (optional for client-side `LeafletMap.jsx`; falls back to OpenStreetMap if blank).
  - `VITE_API_PROXY_TARGET` (default `http://127.0.0.1:8000`).

### 4. Re-Seeding Cases & Ingesting `CASE-004`

To regenerate the three synthetic cases (`CASE-001`–`CASE-003`) and ingest `CASE-004`:

```powershell
python -m backend.modules.module_0_data.seed_cases
```

To ingest `CASE-004` with external NOAA MarineCadastre AIS or Sentinel-1 SAR products (opt-in; see `results/provenance.json`):

```powershell
$env:OILTRACE_CASE004_AIS_FILE = 'C:\path\to\marinecadastre.csv'
$env:OILTRACE_CASE004_SAR_NPY = 'C:\path\to\sentinel1_sigma0_db.npy'
$env:OILTRACE_CASE004_SAR_TIFF = 'C:\path\to\sentinel1_sigma0_vv.tif'
$env:OILTRACE_CASE004_SAR_PREVIEW = 'C:\path\to\sentinel1_preview.png'
$env:OILTRACE_CASE004_SAR_METADATA = 'C:\path\to\sentinel1_metadata.json'
python -m backend.modules.module_0_data.real_data_ingestor
```

---

## Verification

Run from the repository root:

```powershell
# Backend unit, API, and multi-scenario E2E pipeline tests
$env:PYTHONWARNINGS='ignore'
python -m unittest discover -s backend\tests -p 'test_*.py' -v

# Frontend production build & linter
cd frontend
npm.cmd run build
npm.cmd run lint
```

### Training the SAR U-Net

```powershell
python -m backend.modules.module_a_detection.train_sar_model --epochs 5 --batch_size 4 --save_path models/checkpoints/sar_unet_best.pt
```

Or use [notebooks/train_sar_unet_colab.ipynb](notebooks/train_sar_unet_colab.ipynb) for GPU training in Google Colab.
