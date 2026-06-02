import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Import initialization scripts
from .initialization import init_db, run_auto_import
from .routers import auth_router, analytics_router, data_router

# Changed parameter name to 'fastapi_app' to avoid shadowing global 'app' variable
@asynccontextmanager
async def lifespan(fastapi_app: FastAPI):
    init_db()
    asyncio.create_task(asyncio.to_thread(run_auto_import))
    yield

app = FastAPI(
    title="Eco Birds Analytics API",
    description="Integrated air pollution and bird occurrence data analysis.",
    version="1.0.0",
    lifespan=lifespan
)

# === CORS Configuration ===
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"]
)

# === Include Routers ===
app.include_router(auth_router.router)
app.include_router(analytics_router.router)
app.include_router(data_router.router)