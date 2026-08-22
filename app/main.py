import os
import json
from pathlib import Path
from dotenv import load_dotenv
from jinja2 import Environment, FileSystemLoader
from openai import OpenAI, APIConnectionError, APIError
from pydantic import ValidationError

from app.schemas import EvaluationResponse

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434") + "/v1"

# Инициализация окружения и путей
load_dotenv()
BASE_DIR = Path(__file__).resolve().parent.parent
PROMPTS_DIR = BASE_DIR / "prompts"
env = Environment(loader=FileSystemLoader(str(PROMPTS_DIR)))
sys_template = env.get_template("evaluator_system.j2")
user_template = env.get_template("evaluator_user.j2")

def load_json(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)

def preprocess_raw_input(raw_brief: str, raw_creatives: str, model_name: str = "qwen2.5:7b") -> tuple[dict, list]:
    """
    Преобразует сырой, неструктурированный текст в строгие JSON-объекты.
    """
    client = OpenAI(api_key="ollama", base_url=OLLAMA_BASE_URL)
    
    system_prompt = """Ты — строгий ассистент по извлечению данных. Твоя задача — преобразовать сырой текст в строгий JSON.
    Никаких объяснений, никаких вступлений, никакого markdown (без ```json). Только валидный JSON.
    Структура ответа должна быть строго такой:
    {
      "brief": {
        "objective": "цель проекта",
        "target_audience": "целевая аудитория",
        "key_message": "ключевое сообщение",
        "constraints": ["ограничение 1", "ограничение 2"]
      },
      "creatives": [
        {"creative_id": "cr_1", "title": "название", "description": "описание"}
      ]
    }
    Если каких-то данных нет, оставляй пустые строки, но сохраняй структуру ключей."""
    
    user_prompt = f"Сырой текст брифа:\n{raw_brief}\n\nСырые описания креативов:\n{raw_creatives}"
    
    try:
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.0,
            response_format={"type": "json_object"}
        )
        raw_json = response.choices[0].message.content
        
        # Агрессивная очистка от markdown-оберток
        raw_json = raw_json.strip()
        if raw_json.startswith("```json"): raw_json = raw_json[7:]
        if raw_json.startswith("```"): raw_json = raw_json[3:]
        if raw_json.endswith("```"): raw_json = raw_json[:-3]
        raw_json = raw_json.strip()
        
        parsed = json.loads(raw_json)
        return parsed.get("brief", {}), parsed.get("creatives", [])
        
    except json.JSONDecodeError as e:
        raise ValueError(f"LLM вернула невалидный JSON. Сырой ответ: {raw_json}")
    except Exception as e:
        raise RuntimeError(f"Ошибка при вызове LLM: {e}")

# === ГЛАВНАЯ БИЗНЕС-ЛОГИКА ===
def evaluate_creatives(brief_data: dict, creatives_data: list, model_name: str = "qwen2.5:7b") -> EvaluationResponse:
    """
    Принимает словари/списки данных, отправляет в LLM и возвращает валидированный Pydantic-объект.
    """
    # Рендерим промпты
    system_prompt = sys_template.render()
    user_prompt = user_template.render(
        brief=json.dumps(brief_data, ensure_ascii=False, indent=2),
        creatives=json.dumps(creatives_data, ensure_ascii=False, indent=2)
    )

    # Клиент для Ollama
    client = OpenAI(
        api_key="ollama",
        base_url=OLLAMA_BASE_URL
    )

    try:
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.0,
            response_format={"type": "json_object"}
        )
        llm_output = response.choices[0].message.content
    except APIConnectionError:
        raise ConnectionError("Не удалось подключиться к Ollama. Убедись, что она запущена.")
    except APIError as e:
        raise RuntimeError(f"Ошибка API: {e.status_code} - {e.message}")

    # Валидация (вот здесь твой код обрывался ранее)
    try:
        return EvaluationResponse.model_validate_json(llm_output)
    except ValidationError as e:
        raise ValueError(f"Ошибка валидации Pydantic. LLM вернула не тот формат. Ошибка: {e}\nСырой ответ LLM: {llm_output}")