from pydantic import BaseModel, Field


class EvaluateRequest(BaseModel):
    """Входные значения, проверяемые на сервере."""

    load: float = Field(..., ge=0, le=100, description="Загрузка канала, %")
    delay: float = Field(..., ge=0, le=200, description="Задержка, мс")
    errors: float = Field(..., ge=0, le=10, description="Доля ошибок передачи, %")


class SurfaceRequest(BaseModel):
    """Параметры построения поверхности отклика."""

    errors: float = Field(1.0, ge=0, le=10, description="Фиксированная доля ошибок, %")
    steps: int = Field(24, ge=8, le=48, description="Число шагов сетки")


class ScenarioRequest(BaseModel):
    """Параметры сценарного анализа."""

    runs: int = Field(1000, ge=50, le=5000, description="Количество испытаний")
    seed: int | None = Field(None, description="Зерно генератора (для воспроизводимости)")
