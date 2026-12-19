from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.recipes import router as recipes_router

app = FastAPI(
    title="Andaaz Se API",
    description="Multimodal Cooking Knowledge Transfer",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(recipes_router)


@app.get("/")
def root():

    return {
        "application": "Andaaz Se",
        "status": "running"
    }


@app.get("/api/health")
def health():

    return {"status": "healthy"}