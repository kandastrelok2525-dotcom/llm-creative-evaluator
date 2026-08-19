import streamlit as st
import json
import sys
from pathlib import Path

# Добавляем корень проекта в путь, чтобы Streamlit видел наши модули
sys.path.insert(0, str(Path(__file__).parent.parent))

# Импортируем нашу чистую бизнес-логику и схему
from app.main import evaluate_creatives
from app.schemas import EvaluationResponse

# --- Конфигурация страницы ---
st.set_page_config(page_title="AI Creative Evaluator", layout="wide", page_icon="🎨")

st.title("🎨 AI Creative Evaluator")
st.markdown("### Автоматическая оценка креативов на соответствие техническому брифу")
st.caption("Powered by Pydantic, Jinja2 & Local LLM (Ollama)")

# --- Сайдбар ---
with st.sidebar:
    st.title("⚙️ Настройки")
    
    model_option = st.selectbox(
        "Модель для инференса",
        ["qwen2.5:7b", "qwen2.5:14b", "llama3.2:3b"],
        index=0
    )
    
    st.divider()
    st.markdown("""
    **Статус системы:**
    - 🔬 **Архитектура:** Pydantic v2 + Jinja2
    - 🖥️ **Инференс:** Локальный (Ollama)
    - 📊 **Версия:** MVP 1.0
    """)

# --- Функция отображения результатов ---
def display_results(results: EvaluationResponse):
    for res in results.results:
        with st.container(border=True): # Красивая рамка вокруг каждого креатива
            st.subheader(f"🎯 Креатив: `{res.creative_id}`")
            
            col1, col2, col3, col4 = st.columns(4)
            
            # Цветовая индикация метрик
            def get_color(score, threshold=7):
                return "color: green; font-weight: bold;" if score >= threshold else "color: orange; font-weight: bold;"
            
            col1.metric("Brand Alignment", f"{res.brand_alignment}/10")
            col2.metric("Constraint Compliance", f"{res.constraint_compliance}/10")
            col3.metric("Message Clarity", f"{res.message_clarity}/10")
            
            # Вердикт и общий балл
            if res.verdict == "PASS":
                col4.metric("Total Score", f"{res.total_score}/10", delta="PASS", delta_color="normal")
                st.success(f"✅ **ВЕРДИКТ: {res.verdict}** — Креатив одобрен")
            elif res.verdict == "FAIL":
                col4.metric("Total Score", f"{res.total_score}/10", delta="FAIL", delta_color="inverse")
                st.error(f"❌ **ВЕРДИКТ: {res.verdict}** — Креатив отклонен")
            else:
                col4.metric("Total Score", f"{res.total_score}/10", delta="REVISION", delta_color="off")
                st.warning(f"⚠️ **ВЕРДИКТ: {res.verdict}** — Требуется доработка")
            
            st.info(f"💬 **Фидбек арт-директора:** {res.feedback}")
            
            with st.expander("📋 Показать исходный JSON"):
                st.json(res.model_dump())

# --- Основная логика ---
st.divider()
st.subheader("🚀 Запуск оценки")

# Загружаем тестовые данные по умолчанию (из наших файлов)
BASE_DIR = Path(__file__).parent.parent
try:
    with open(BASE_DIR / "data" / "raw" / "sample_brief.json", "r", encoding="utf-8") as f:
        default_brief = json.load(f)
    with open(BASE_DIR / "data" / "raw" / "sample_creatives.json", "r", encoding="utf-8") as f:
        default_creatives = json.load(f)
except FileNotFoundError:
    st.error("Не найдены тестовые данные в папке data/raw/")
    default_brief, default_creatives = {}, []

col_btn1, col_btn2 = st.columns([1, 3])
with col_btn1:
    run_button = st.button("▶️ Оценить креативы", type="primary", use_container_width=True)

if run_button:
    with st.spinner("🧠 ИИ-аудитор анализирует креативы (это может занять 10-30 секунд)..."):
        try:
            # Вызываем нашу чистую функцию из app.main!
            results = evaluate_creatives(default_brief, default_creatives, model_name=model_option)
            display_results(results)
            
        except ConnectionError as e:
            st.error(f"🔌 **Ошибка соединения:** {e}")
            st.info("💡 Убедись, что Ollama запущена (иконка ламы в трее) и модель скачана (`ollama list`).")
            
            # Показываем мок-данные, чтобы UI не был пустым
            st.warning("Показываю демо-результат, чтобы ты видела, как будет выглядеть интерфейс:")
            mock_json = {
              "results": [
                {"creative_id": "cr_01_minimal", "brand_alignment": 9, "constraint_compliance": 10, "message_clarity": 8, "total_score": 9.0, "verdict": "PASS", "feedback": "Все ограничения соблюдены."},
                {"creative_id": "cr_02_stock_fail", "brand_alignment": 4, "constraint_compliance": 0, "message_clarity": 5, "total_score": 3.1, "verdict": "FAIL", "feedback": "Нарушение: стоковые фото и рукопожатия запрещены брифом."}
              ]
            }
            display_results(EvaluationResponse.model_validate_json(json.dumps(mock_json)))
            
        except Exception as e:
            st.error(f"❌ **Критическая ошибка:** {e}")
else:
    st.info("👆 Нажми кнопку 'Оценить креативы', чтобы запустить пайплайн.")