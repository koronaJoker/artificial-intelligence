"""Веб-приложение для оценки загруженности компьютерной сети.

Запуск:  uvicorn app.main:app --reload
Открыть: http://127.0.0.1:8000
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .fuzzy import evaluate, export_model
from .fuzzy.analysis import scenario, surface
from .fuzzy.model import VARIABLES
from .schemas import EvaluateRequest, ScenarioRequest, SurfaceRequest

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

FIELD_LABELS = {
    "load": "Загрузка канала",
    "delay": "Задержка",
    "errors": "Доля ошибок",
}


def _field_message(error: dict) -> str:
    """Понятное сообщение об ошибке для конкретного поля."""
    field = str(error.get("loc", ["", ""])[-1])
    name = FIELD_LABELS.get(field, field)
    error_type = error.get("type", "")
    variable = VARIABLES.get(field)

    if error_type == "missing":
        return f"{name}: значение не указано."
    if error_type in {"float_parsing", "int_parsing", "float_type", "int_type"}:
        return f"{name}: введите число."
    if error_type in {"less_than_equal", "greater_than_equal"} and variable:
        return (
            f"{name}: допустимый диапазон "
            f"{variable.low:g}–{variable.high:g} {variable.unit}."
        )
    return f"{name}: {error.get('msg', 'некорректное значение')}"


app = FastAPI(
    title="Оценка загруженности компьютерной сети",
    description="Нечёткая модель Мамдани: загрузка канала, задержка, доля ошибок.",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Понятные сообщения об ошибках вместо стандартного 422."""
    messages = [_field_message(error) for error in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": "; ".join(messages)})


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/model")
def model() -> dict:
    """Шкалы, термы и правила для отрисовки интерфейса."""
    return export_model()


@app.post("/api/evaluate")
def evaluate_request(payload: EvaluateRequest) -> dict:
    return evaluate(payload.load, payload.delay, payload.errors)


@app.post("/api/surface")
def surface_request(payload: SurfaceRequest) -> dict:
    """Поверхность «загрузка × задержка» при фиксированной доле ошибок."""
    return surface(payload.errors, payload.steps)


@app.post("/api/scenario")
def scenario_request(payload: ScenarioRequest) -> dict:
    """Распределение состояний сети на случайных входных значениях."""
    return scenario(payload.runs, payload.seed)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
