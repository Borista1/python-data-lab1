from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Query
from src.api.service import Service
from src.api.schemas import PredictIn, Prediction, Health, Group, Importance


@asynccontextmanager
async def lifespan(app):
    app.state.service = Service()
    yield


app = FastAPI(title="Населённые пункты GeoNames", lifespan=lifespan)


@app.get("/health", response_model=Health)
def health():
    return app.state.service.health()


@app.get("/groups/{name}/stats", response_model=Group)
def group_stats(name: str):
    service = app.state.service
    if service.frame is None:
        raise HTTPException(503, "Соберите витрину командой python -m src.features")
    result = service.group(name)
    if result is None:
        raise HTTPException(404, "Неизвестный континент")
    return result


@app.get("/features/top", response_model=list[Importance])
def top(limit: int = Query(10, ge=1, le=10)):
    values = app.state.service.importance
    if values is None:
        raise HTTPException(503, "Сначала запустите python -m src.models")
    return values[:limit]


@app.post("/predict", response_model=Prediction)
def predict(item: PredictIn):
    if app.state.service.model is None:
        raise HTTPException(503, "Модель отсутствует. Запустите python -m src.models")
    return app.state.service.predict(item)
