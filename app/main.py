import os
import json
from pathlib import Path
from dotenv import load_dotenv
from jinja2 import Environment, FileSystemLoader
from openai import OpenAI, APIError, APIConnectionError
from pydantic import ValidationError

from app.schemas import EvaluationResponse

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

# === ГЛАВНАЯ БИЗНЕС-ЛОГИКА (Теперь её можно импортировать в Streamlit) ===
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
        base_url="http://localhost:11434/v1"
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

    # Валидация
    try:
        return EvaluationResponse.model_validate_json(llm_output)
    except ValidationError as e:
        raise ValueError(f"LLM вернула невалидный JSON. Ошибка Pydantic: {e}\nСырой ответ: {llm_output}")


# === ТОЧКА ВХОДА ДЛЯ КОНСОЛИ (Чтобы мы могли тестировать скрипт напрямую) ===
def main():
    print("🚀 Запуск пайплайна оценки креативов (CLI Mode)...")
    try:
        brief = load_json(BASE_DIR / "data" / "raw" / "sample_brief.json")
        creatives = load_json(BASE_DIR / "data" / "raw" / "sample_creatives.json")
        
        print("📡 Отправляем запрос к локальной Ollama...")
        result = evaluate_creatives(brief, creatives, model_name="qwen2.5:7b")
        
        print("✅ Успешно! Pydantic принял JSON.")
        print(f"📊 Обработано креативов: {len(result.results)}")
        for res in result.results:
            print(f"   - {res.creative_id}: {res.verdict} (Score: {res.total_score})")
            print(f"     Feedback: {res.feedback}")
            
    except Exception as e:
        print(f"❌ Критическая ошибка: {e}")

if __name__ == "__main__":
    main()