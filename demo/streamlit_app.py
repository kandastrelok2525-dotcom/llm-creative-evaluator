import streamlit as st
import json
import sys
import io
from pathlib import Path
import pandas as pd
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.main import evaluate_creatives, preprocess_raw_input

st.set_page_config(page_title="Creative Audit", layout="wide", page_icon="📊")

# ==========================================
# CSS (обычная строка, без f — фигурные скобки безопасны)
# ==========================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Onest:wght@300;400;500;600;700;800&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&display=swap');
.stApp { background-color: #EEF0F6 !important; font-family: 'Inter', sans-serif !important; }
header[data-testid="stHeader"] { display: none; }
section[data-testid="stSidebar"] { background: #FFFFFF !important; border-right: 1px solid #E4E7F0 !important; }
.stButton>button {
    background: #3B5BFC !important; color: #fff !important; border-radius: 12px !important;
    font-family: 'Onest', sans-serif !important; font-weight: 600 !important;
    border: none !important; padding: 12px 24px !important;
    box-shadow: 0 4px 14px rgba(59,91,252,0.30) !important;
}
.stButton>button:hover { opacity: 0.90 !important; }
/* Базовые стили для кнопок скачивания */
div[data-testid="stDownloadButton"] > button {
    border: none !important;
    border-radius: 12px !important;
    color: #fff !important;
    font-family: 'Onest', sans-serif !important;
    font-weight: 600 !important;
    padding: 12px 24px !important;
}
div[data-testid="stDownloadButton"] > button:hover { opacity: 0.9 !important; }

/* JSON — синий (primary) */
div[data-testid="stDownloadButton"] > button[data-testid="stBaseButton-primary"] {
    background: #3B5BFC !important;
    box-shadow: 0 4px 14px rgba(59,91,252,0.30) !important;
}

/* Excel — зелёный (secondary) */
div[data-testid="stDownloadButton"] > button[data-testid="stBaseButton-secondary"] {
    background: #39E371 !important;
    box-shadow: 0 4px 14px rgba(57,227,113,0.30) !important;
}
textarea { background: #FFFFFF !important; color: #1A203B !important; border-radius: 12px !important; }
.stat-card { border-radius: 20px; padding: 24px; color: white; }
.stat-card-blue { background: #3B5BFC; }
.stat-card-green { background: #22C55E; }
.stat-card-coral { background: #F4845F; }
.stat-title { font-size: 14px; opacity: 0.9; text-transform: uppercase; letter-spacing: 0.5px; font-weight: 500; }
.stat-value { font-size: 42px; font-weight: 800; margin-top: 4px; font-family: 'Onest', sans-serif; line-height: 1; }
.stat-sub { font-size: 12px; opacity: 0.8; margin-top: 4px; }
.creative-card {
    background: #FFFFFF; border-radius: 20px; padding: 24px; margin-bottom: 24px;
    box-shadow: 0 1px 3px rgba(17,24,39,0.06), 0 4px 16px rgba(17,24,39,0.04);
}
.creative-card.pass { border-left: 6px solid #22C55E; }
.creative-card.fail { border-left: 6px solid #EF4444; }
.creative-card.warn { border-left: 6px solid #F4845F; }
.card-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 24px; }
.card-title-sub { font-size: 11px; color: #9CA3AF; font-weight: 600; text-transform: uppercase; letter-spacing: 1px; }
.card-title-main { font-family: 'Onest', sans-serif; font-weight: 700; font-size: 24px; color: #1A203B; margin-top: 4px; margin-bottom: 12px; }
.card-score-container { text-align: right; }
.card-score-label { font-size: 11px; color: #9CA3AF; font-weight: 600; text-transform: uppercase; }
.card-score-value { font-size: 42px; font-weight: 800; font-family: 'Onest', sans-serif; line-height: 1; }
.score-pass { color: #22C55E; }
.score-fail { color: #EF4444; }
.score-warn { color: #F4845F; }
.badge { padding: 6px 14px; border-radius: 8px; font-weight: 700; font-size: 11px; text-transform: uppercase; display: inline-block; }
.badge-pass { background: #F0FDF4; color: #22C55E; border: 1px solid rgba(34,197,94,0.25); }
.badge-fail { background: #FEF2F2; color: #EF4444; border: 1px solid rgba(239,68,68,0.25); }
.badge-warn { background: #FEF3EE; color: #F4845F; border: 1px solid rgba(244,132,95,0.25); }
.metrics-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-bottom: 24px; }
.metric-item { background: #F7F8FC; padding: 16px; border-radius: 14px; }
.metric-label { font-size: 11px; color: #9CA3AF; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 8px; }
.metric-value-container { font-size: 28px; font-weight: 700; color: #1A203B; font-family: 'Onest', sans-serif; margin-bottom: 12px; display: flex; align-items: baseline; }
.metric-sub { font-size: 14px; color: #9CA3AF; font-weight: 500; margin-left: 2px; }
.metric-value-fail { color: #EF4444; }
.metric-value-success { color: #22C55E; }
.progress-bg { height: 6px; background: #E4E7F0; border-radius: 99px; overflow: hidden; width: 100%; }
.progress-fill { height: 100%; border-radius: 99px; }
.fill-blue { background: #3B5BFC; }
.fill-green { background: #22C55E; }
.fill-red { background: #EF4444; }
.feedback-text { color: #5A6070; font-size: 14px; line-height: 1.6; margin: 0; }
.feedback-label { color: #3B5BFC; font-weight: 600; }
.score-block { background: #EEF1FF; border-radius: 16px; padding: 16px; margin-bottom: 16px; }
.score-label { font-size: 11px; color: #3B5BFC; font-weight: 600; text-transform: uppercase; margin-bottom: 4px; }
.score-value { font-size: 32px; font-weight: 800; color: #3B5BFC; font-family: 'Onest', sans-serif; }
.sidebar-section { margin-top: 24px; margin-bottom: 8px; font-size: 10px; color: #9CA3AF; font-weight: 600; text-transform: uppercase; letter-spacing: 1px; }
.sidebar-text { font-size: 13px; color: #5A6070; line-height: 1.6; }
.status-ready {
    background: #F0FDF4; border: 1px solid rgba(34,197,94,0.25); border-radius: 12px;
    padding: 12px 14px; font-family: 'Onest', sans-serif; font-weight: 600;
    color: #22C55E; font-size: 13px; display: flex; align-items: center; gap: 8px;
}
.status-dot { width: 8px; height: 8px; background: #22C55E; border-radius: 50%; }
</style>
""", unsafe_allow_html=True)

if 'results' not in st.session_state:
    st.session_state['results'] = None

# ==========================================
# САЙДБАР — структура СТАТИЧНА (ничего не появляется/не исчезает)
# ==========================================
with st.sidebar:
    st.markdown('<div style="font-family: \'Onest\', sans-serif; font-weight: 800; font-size: 22px; color: #1A203B; margin-bottom: 24px;">Creative<span style="color: #3B5BFC;">Audit</span> <span style="background: #EEF0F6; padding: 4px 10px; border-radius: 8px; font-size: 12px; color: #5A6070; font-weight: 500; margin-left: 8px;">v1.0</span></div>', unsafe_allow_html=True)

    if st.session_state['results'] is not None:
        _r = st.session_state['results'].results
        _avg = sum(x.total_score for x in _r) / len(_r) if _r else 0.0
        _avg_text = f"{_avg:.1f}"
    else:
        _avg_text = "—"

    st.markdown(f'<div class="score-block"><div class="score-label">Средний балл</div><div class="score-value">{_avg_text}</div></div>', unsafe_allow_html=True)

    st.markdown('<div class="sidebar-section">Как использовать</div>', unsafe_allow_html=True)
    st.markdown('<div class="sidebar-text">1. Выберите модель<br>2. Загрузите файлы JSON<br>3. Или введите текст во вкладке «Свободный ввод»<br>4. Нажмите «Запустить проверку»</div>', unsafe_allow_html=True)

    st.markdown('<div class="sidebar-section">Модель</div>', unsafe_allow_html=True)
    model_option = st.selectbox("Модель", ["qwen2.5:7b", "qwen2.5:14b", "llama3.2:3b"], index=0, label_visibility="collapsed")

    st.markdown('<div class="sidebar-section">Статус</div>', unsafe_allow_html=True)
    today = datetime.now().strftime('%d.%m.%Y')
    st.markdown(f'<div class="status-ready"><div class="status-dot"></div>ГОТОВ<span style="margin-left: auto; color: #9CA3AF; font-weight: 400; font-size: 12px;">{today}</span></div>', unsafe_allow_html=True)

# ==========================================
# ШАПКА + ВКЛАДКИ (всегда на месте)
# ==========================================
st.markdown('<h1 style="font-family: \'Onest\', sans-serif; font-weight: 800; color: #1A203B; margin-bottom: 4px;">Creative Audit</h1>', unsafe_allow_html=True)
st.markdown('<p style="color: #5A6070; font-size: 16px; margin-top: 0; margin-bottom: 24px;">Проверка креативов на соответствие брифу</p>', unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["Загрузка файлов", "Тестовый пример", "Свободный ввод"])

with tab1:
    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<div style="font-size: 14px; color: #1A203B; margin-bottom: 8px; font-weight: 600;">Бриф (JSON)</div>', unsafe_allow_html=True)
        brief_file = st.file_uploader("Бриф", type=["json"], key="brief_upload", label_visibility="collapsed")
    with col2:
        st.markdown('<div style="font-size: 14px; color: #1A203B; margin-bottom: 8px; font-weight: 600;">Креативы (JSON)</div>', unsafe_allow_html=True)
        creatives_file = st.file_uploader("Креативы", type=["json"], key="creatives_upload", label_visibility="collapsed")
    if st.button("Запустить проверку", type="primary", use_container_width=True, key="btn_1"):
        if brief_file and creatives_file:
            with st.spinner("Анализируем креативы..."):
                try:
                    st.session_state['results'] = evaluate_creatives(json.load(brief_file), json.load(creatives_file), model_name=model_option)
                except Exception as e:
                    st.error(f"Ошибка: {e}")
        else:
            st.warning("Загрузите оба файла перед запуском")

with tab2:
    if st.button("Запустить проверку тестовых данных", type="primary", use_container_width=True, key="btn_2"):
        BASE_DIR = Path(__file__).parent.parent
        try:
            with open(BASE_DIR / "data" / "raw" / "sample_brief.json", "r", encoding="utf-8") as f:
                default_brief = json.load(f)
            with open(BASE_DIR / "data" / "raw" / "sample_creatives.json", "r", encoding="utf-8") as f:
                default_creatives = json.load(f)
            with st.spinner("Анализируем..."):
                st.session_state['results'] = evaluate_creatives(default_brief, default_creatives, model_name=model_option)
        except FileNotFoundError:
            st.error("Тестовые данные не найдены в папке data/raw/")

with tab3:
    raw_brief_text = st.text_area("Бриф / ТЗ", height=120, placeholder="Пример: 'Нужен баннер для зумеров. Цвета: зеленый и белый. Важно: не использовать стоковые фото.'")
    raw_creatives_text = st.text_area("Описания креативов", height=120, placeholder="Пример:\n- Креатив 1: Зеленый фон, фото реального курьера.\n- Креатив 2: Стоковая фотография улыбающейся семьи.")
    if st.button("Структурировать и оценить", type="primary", use_container_width=True, key="btn_3"):
        if raw_brief_text.strip() and raw_creatives_text.strip():
            try:
                with st.spinner("Шаг 1: Структурируем текст..."):
                    structured_brief, structured_creatives = preprocess_raw_input(raw_brief_text, raw_creatives_text, model_name=model_option)
                with st.expander("Показать извлеченную структуру", expanded=True):
                    st.json({"brief": structured_brief, "creatives": structured_creatives})
                with st.spinner("Шаг 2: Оцениваем..."):
                    st.session_state['results'] = evaluate_creatives(structured_brief, structured_creatives, model_name=model_option)
            except Exception as e:
                st.error(f"Ошибка: {e}")
        else:
            st.warning("Заполните оба текстовых поля")

# ==========================================
# СЕКЦИЯ РЕЗУЛЬТАТОВ — всегда на месте (стабильное дерево DOM)
# ==========================================
st.divider()

if st.session_state['results'] is None:
    st.info("Результатов пока нет. Запустите проверку в одной из вкладок выше.")
else:
    results_data = st.session_state['results']
    total = len(results_data.results)
    passed = sum(1 for r in results_data.results if r.verdict == "PASS")
    pass_rate = (passed / total * 100) if total > 0 else 0
    avg_score = sum(r.total_score for r in results_data.results) / total if total > 0 else 0

    # ВНИМАНИЕ: все теги прижаты к левому краю, иначе Markdown сочтет это кодом
    st.markdown(f"""<div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 24px; margin-bottom: 32px;">
<div class="stat-card stat-card-blue">
<div class="stat-title">Проверено</div>
<div class="stat-value">{total}</div>
</div>
<div class="stat-card stat-card-green">
<div class="stat-title">Прошли</div>
<div class="stat-value">{int(pass_rate)}%</div>
<div class="stat-sub">Pass Rate</div>
</div>
<div class="stat-card stat-card-coral">
<div class="stat-title">Средний балл</div>
<div class="stat-value">{avg_score:.1f}</div>
<div class="stat-sub">Avg. Score</div>
</div>
</div>
<h2 style="font-family: 'Onest', sans-serif; color: #1A203B; margin-bottom: 24px;">Результаты ({total} креативов)</h2>""", unsafe_allow_html=True)

    for idx, res in enumerate(results_data.results, 1):
        if res.verdict == "PASS":
            card_class, score_class, badge_class, verdict_text = "pass", "score-pass", "badge-pass", "PASS"
        elif res.verdict == "FAIL":
            card_class, score_class, badge_class, verdict_text = "fail", "score-fail", "badge-fail", "FAIL"
        else:
            card_class, score_class, badge_class, verdict_text = "warn", "score-warn", "badge-warn", "NEEDS_REVISION"

        brand_pct = (res.brand_alignment / 10) * 100
        constraint_pct = (res.constraint_compliance / 10) * 100
        clarity_pct = (res.message_clarity / 10) * 100
        constraint_val_class = "metric-value-success" if res.constraint_compliance == 10 else "metric-value-fail"
        constraint_fill_class = "fill-green" if res.constraint_compliance == 10 else "fill-red"

        # ВНИМАНИЕ: теги прижаты к левому краю. НЕ форматируй этот блок автоотступами!
        st.markdown(f"""<div class="creative-card {card_class}">
<div class="card-header">
<div>
<div class="card-title-sub">КРЕАТИВ №{idx}</div>
<div class="card-title-main">{res.creative_id}</div>
<span class="badge {badge_class}">{verdict_text}</span>
</div>
<div class="card-score-container">
<div class="card-score-label">БАЛЛ</div>
<div class="card-score-value {score_class}">{res.total_score:.1f}</div>
</div>
</div>
<div class="metrics-grid">
<div class="metric-item">
<div class="metric-label">БРЕНД</div>
<div class="metric-value-container">{res.brand_alignment}<span class="metric-sub">/10</span></div>
<div class="progress-bg"><div class="progress-fill fill-blue" style="width: {brand_pct}%;"></div></div>
</div>
<div class="metric-item">
<div class="metric-label">ОГРАНИЧЕНИЯ</div>
<div class="metric-value-container {constraint_val_class}">{res.constraint_compliance}<span class="metric-sub">/10</span></div>
<div class="progress-bg"><div class="progress-fill {constraint_fill_class}" style="width: {constraint_pct}%;"></div></div>
</div>
<div class="metric-item">
<div class="metric-label">ЯСНОСТЬ</div>
<div class="metric-value-container">{res.message_clarity}<span class="metric-sub">/10</span></div>
<div class="progress-bg"><div class="progress-fill fill-blue" style="width: {clarity_pct}%;"></div></div>
</div>
</div>
<p class="feedback-text"><span class="feedback-label">Фидбек:</span> {res.feedback}</p>
</div>""", unsafe_allow_html=True)

    col_btn1, col_btn2, _ = st.columns([1, 1, 3])
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    
    with col_btn1:
        st.download_button(
            "Скачать JSON",
            data=results_data.model_dump_json(indent=2, ensure_ascii=False),
            file_name=f"evaluation_results_{timestamp}.json",
            mime="application/json",
            use_container_width=True,
            type="primary",  # <-- делаем кнопку синей
            key="dl_json"
        )
    
    with col_btn2:
        df = pd.DataFrame([r.model_dump() for r in results_data.results])
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Results')
        st.download_button(
            "Скачать Excel",
            data=output.getvalue(),
            file_name=f"evaluation_results_{timestamp}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            # type="primary" НЕ добавляем — она будет secondary (зелёная по CSS)
            key="dl_excel"
        )