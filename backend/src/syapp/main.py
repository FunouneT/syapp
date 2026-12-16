from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from syapp.views import router
from syapp.paths import STATIC_DIR

app = FastAPI()
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(router)

@app.get("/health", tags=["service"])
def health() -> dict[str, str]:
    return {"status": "ok", "app": "syapp"}
