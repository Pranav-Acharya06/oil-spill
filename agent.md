# Agent Handoff Notes

## Project

Oil-spill investigation pipeline with a FastAPI backend and React/Vite frontend.

## Architecture

- `backend/modules/module_0_data`: case management, environmental loading, AIS storage, and compatibility validation.
- `backend/modules/module_a_detection`: SAR preprocessing, U-Net/classical detection, and spill characterization.
- `backend/modules/module_b_drift`: backward hindcast and forward forecast using environmental vector fields.
- `backend/modules/module_c_attribution`: AIS candidate filtering, multi-factor scoring, and investigation dossier generation.
- `backend/api`: HTTP routes under `/api/v1`.
- `frontend/src`: pipeline UI views and API client.
- `data/cases`: three seeded scenarios: Mumbai Offshore, Singapore Strait, and Persian Gulf.

## Phase 6 status

Phase 6 is complete. The multi-scenario end-to-end benchmark covers all three cases and all pipeline modules. The full backend suite passes:

```text
Ran 54 tests ... OK
```

The frontend production build also passes with `npm.cmd run build`.

## Important completed fixes

- Compatibility validation returns a list of check records with `check_name`, `status`, and `message` fields.
- Environmental current responses expose a compact `grid` field while retaining `spatial_domain`.
- Hindcast and forecast responses include per-particle trajectories.
- AIS attribution uses a practical minimum search envelope for sparse observations.
- Spill characterization exposes both `elongation` and `elongation_ratio` for client compatibility.

## Verification commands

Run from the repository root:

```powershell
$env:PYTHONWARNINGS='ignore'
python -m unittest discover -s backend\tests -p 'test_*.py' -q
cd frontend
npm.cmd run build
npm.cmd run lint
```

## Known non-blocking items

`npm.cmd run lint` succeeds but reports existing warnings for unused imports/props and a couple of React hook dependency checks. These do not currently block the Phase 6 benchmark or production build.

## Map provider

TomTom is the preferred map provider. Set `TOMTOM_API_KEY` for the backend's
Folium maps. Set `VITE_TOMTOM_API_KEY` in `frontend/.env` for the client-side
Leaflet map. `frontend/.env.example` contains both settings, including
`VITE_API_PROXY_TARGET` for a backend running on a non-default port. If no
TomTom key is configured, maps use OpenStreetMap instead.

## CASE-004 real-data ingestion

The real-data ingestor supports local external products through environment
variables. These are opt-in so a seed run never silently labels generated demo
data as real observations:

```powershell
$env:OILTRACE_CASE004_AIS_FILE = 'C:\path\to\marinecadastre.csv'
$env:OILTRACE_CASE004_SAR_NPY = 'C:\path\to\sentinel1_sigma0_db.npy'
$env:OILTRACE_CASE004_SAR_TIFF = 'C:\path\to\sentinel1_sigma0_vv.tif'
$env:OILTRACE_CASE004_SAR_PREVIEW = 'C:\path\to\sentinel1_preview.png'
$env:OILTRACE_CASE004_SAR_METADATA = 'C:\path\to\sentinel1_metadata.json'
python -m backend.modules.module_0_data.real_data_ingestor
```

The generated `results/provenance.json` records whether each artifact came
from an imported product, Open-Meteo, or the calibrated demo fallback.

## Working conventions

- Run Python tests from the repository root so `backend.main` resolves correctly.
- Do not reset or discard the existing uncommitted project files; the repository currently has no commits and the project directories are untracked.
- Generated case artifacts are intentionally stored under `data/cases` and may be refreshed by API tests.
