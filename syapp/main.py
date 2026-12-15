from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .views import router

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
app.include_router(router)

@app.get("/health", tags=["service"])
def health() -> dict[str, str]:
    return {"status": "ok", "app": "syapp"}
