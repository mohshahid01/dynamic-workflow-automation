from fastapi import FastAPI

from app.core.config import settings
from app.database.base import check_database_connection

from app.routers.auth import router as auth_router
from app.routers.forms import router as forms_router
from app.routers.fields import router as fields_router
from app.routers.share_links import router as share_links_router
from app.routers.submissions import router as submissions_router
from app.routers.rules import router as rules_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.PROJECT_VERSION,
    description="Dynamic Workflow Automation System",
)

app.include_router(auth_router)
app.include_router(forms_router)
app.include_router(fields_router)
app.include_router(share_links_router)
app.include_router(submissions_router)
app.include_router(rules_router)

@app.on_event("startup")
def startup_event():
    check_database_connection()


@app.get("/")
def home():
    return {
        "message": "Dynamic Workflow Automation System API",
        "status": "running",
    }


@app.get("/health")
def health():
    database_status = check_database_connection()

    return {
        "application": "running",
        "database": "connected" if database_status else "disconnected",
    }
