import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.core.config import settings
from backend.api.routes_module_0 import router as router_module_0
from backend.api.routes_module_a import router as router_module_a
from backend.api.routes_module_b import router as router_module_b
from backend.api.routes_module_c import router as router_module_c

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Maritime Disaster Management System — Oil Spill Detection, Lagrangian Drift Modeling & AIS Vessel Attribution"
)

# Enable CORS for frontend dashboard
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

# Register routers
app.include_router(router_module_0, prefix=settings.API_PREFIX)
app.include_router(router_module_a, prefix=settings.API_PREFIX)
app.include_router(router_module_b, prefix=settings.API_PREFIX)
app.include_router(router_module_c, prefix=settings.API_PREFIX)

@app.get("/api/health", tags=["Health"])
def root_status():
    return {
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "status": "OPERATIONAL",
        "endpoints": f"{settings.API_PREFIX}/cases"
    }

# Mount static frontend build if present
dist_path = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if dist_path.exists():
    assets_dir = dist_path / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/")
    def serve_root():
        index_file = dist_path / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        return {"service": settings.PROJECT_NAME, "status": "OPERATIONAL"}

if __name__ == "__main__":
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
