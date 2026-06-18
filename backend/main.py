from fastapi import FastAPI
from contextlib import asynccontextmanager
from backend.api.routes import router as api_router
from backend.core.config import settings
import sys
import os

# Add the project root to python path so imports work correctly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import DB and Models to auto-create tables
from backend.memory.database import engine, Base
from backend.memory import models
from backend.monitoring.watcher import start_watcher

# Create all tables in the SQLite database
Base.metadata.create_all(bind=engine)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    watch_dir = os.path.join(os.getcwd(), "data", "indexed_folders")
    observer = start_watcher(watch_dir)
    yield
    # Shutdown
    observer.stop()
    observer.join()

app = FastAPI(title=settings.PROJECT_NAME, lifespan=lifespan)

app.include_router(api_router, prefix="/api")

@app.get("/")
def read_root():
    return {"message": f"Welcome to {settings.PROJECT_NAME} API"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
