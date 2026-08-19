from pydantic import BaseModel, Field
from typing import List, Literal

class EvaluationResult(BaseModel):
    creative_id: str = Field(description="ID креатива из входных данных")
    brand_alignment: int = Field(ge=1, le=10, description="Оценка соответствия брендбуку (1-10)")
    constraint_compliance: int = Field(ge=0, le=10, description="Строгая бинарная оценка: 10 (все ок) или 0 (есть нарушение)")
    message_clarity: int = Field(ge=1, le=10, description="Четкость ключевого сообщения (1-10)")
    total_score: float = Field(description="Взвешенный средний балл: (brand*0.4 + constraint*0.3 + message*0.3)")
    verdict: Literal["PASS", "FAIL", "NEEDS_REVISION"] = Field(description="Итоговый вердикт")
    feedback: str = Field(description="Краткий комментарий (макс. 2 предложения) с указанием конкретных фактов")

class EvaluationResponse(BaseModel):
    results: List[EvaluationResult] = Field(description="Список оценок для всех креативов")