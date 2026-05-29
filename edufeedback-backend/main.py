from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import connect_db, disconnect_db
from app.routers import auth_router, course_router, feedback_router, users_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    yield
    await disconnect_db()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
## EduFeedback REST API

Role-based educational feedback platform.

### Roles
- **Admin** — Manage courses, view analytics, ML insights
- **Student** — View courses, submit feedback, view history

### Auth
All endpoints except `/api/v1/auth/signup` and `/api/v1/auth/login`
require a Bearer JWT token. Get it via `POST /api/v1/auth/login`.
    """,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router,     prefix="/api/v1")
app.include_router(course_router.router,   prefix="/api/v1")
app.include_router(feedback_router.router, prefix="/api/v1")
app.include_router(users_router.router,    prefix="/api/v1")


@app.get("/", tags=["Health"])
async def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}
