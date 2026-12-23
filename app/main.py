# Libs
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI

# Dependency
from app.controllers.pages.main_page import router as home_page
from app.controllers.api.scan_controller import router as codeql_scan
from app.controllers.api.settings_controller import router as settings_router
from app.controllers.api.results_controller import router as results_controller
from app.controllers.api.rag_controller import router as rag_router
from app.core.exceptions.base import AppException
from app.core.error_handlers.app_exception_handler import app_exception_handler

# =========
# == App == 
# =========
app = FastAPI(
    title="Verdikt",
    description="Hybrid system for code analysis",
    version="0.0.1"
)

app.add_exception_handler(AppException, app_exception_handler)

# =================
# Mounting frontend
# =================
app.mount("/static", StaticFiles(directory="app/web/static"), name="static") # CSS и JS

# ====================
# Mounting controllers 
# ====================
app.include_router(home_page)
app.include_router(codeql_scan)
app.include_router(settings_router)
app.include_router(results_controller)
app.include_router(rag_router)
# ====================
# Localserver settings
# ====================
if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=11001, reload=True)