import streamlit as st
import streamlit.components.v1 as components
import json
import sys
import io
from pathlib import Path
import pandas as pd
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.main import evaluate_creatives, preprocess_raw_input
from app.schemas import EvaluationResponse

MODELS = ["qwen2.5:7b", "qwen2.5:14b", "llama3.2:3b"]

st.set_page_config(
    page_title="Creative Audit",
    layout="wide",
    initial_sidebar_state="expanded",
)

if "model_option" not in st.session_state:
    st.session_state.model_option = MODELS[0]

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400;0,9..40,500;0,9..40,600;0,9..40,700;1,9..40,400&display=swap');

:root {
    --accent: #D4FB88;
    --accent-hover: #A8D94A;
    --bg: #E4EAF3;
    --card: #FFFFFF;
    --text: #0F172A;
    --text-muted: #475569;
    --border: #B8C4D6;
    --dot: rgba(100, 116, 139, 0.28);
    --fail-bg: #FECACA;
    --revision-bg: #FEF3C7;
    --revision-text: #92400E;
    --pass-bg: #EDF8D4;
    --excel: #217346;
    --excel-hover: #1A5C38;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background-color: var(--bg);
    background-image: radial-gradient(circle, var(--dot) 1px, transparent 1.15px);
    background-size: 20px 20px;
    background-attachment: fixed;
}

[data-testid="stAppViewContainer"] > .main { background: transparent; }

.main .block-container {
    background: var(--card) !important;
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 1.5rem 2rem 2rem 2rem;
    margin-top: 1rem;
    margin-bottom: 2rem;
    box-shadow: 0 4px 20px rgba(15, 23, 42, 0.06);
    max-width: 1100px;
}

.app-header-row {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 1rem;
    margin-bottom: 0.15rem;
}
.app-header h1 {
    font-size: 1.75rem;
    font-weight: 700;
    color: var(--text);
    margin: 0;
    letter-spacing: -0.02em;
}
.app-subtitle {
    color: var(--text-muted);
    font-size: 0.95rem;
    margin: 0.35rem 0 1.1rem 0;
}

[data-testid="stSidebar"] {
    background-color: #FFFFFF !important;
    border-right: 1px solid var(--border);
}
[data-testid="stSidebar"] > div:first-child {
    background-color: #FFFFFF !important;
}
.sidebar-label {
    font-size: 0.7rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--text-muted);
    margin: 0 0 0.45rem 0;
}
.sidebar-about {
    color: var(--text-muted);
    font-size: 0.82rem;
    line-height: 1.5;
    margin: 0 0 1.25rem 0;
}
.sidebar-meta {
    font-size: 0.78rem;
    color: var(--text-muted);
    margin: 0.35rem 0 0 0;
}
.status-ready {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    padding: 0.4rem 0.8rem;
    background: var(--pass-bg);
    border: 1px solid #C5E88A;
    border-radius: 8px;
    font-size: 0.85rem;
    color: var(--text);
    font-weight: 600;
}
.status-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #65A30D;
    box-shadow: 0 0 0 0 rgba(101, 163, 13, 0.55);
    animation: status-pulse 1.6s ease-out infinite;
}
@keyframes status-pulse {
    0%   { box-shadow: 0 0 0 0 rgba(101, 163, 13, 0.55); }
    70%  { box-shadow: 0 0 0 8px rgba(101, 163, 13, 0); }
    100% { box-shadow: 0 0 0 0 rgba(101, 163, 13, 0); }
}

.stButton > button[kind="primary"],
.stButton > button[data-testid="baseButton-primary"] {
    background-color: var(--accent) !important;
    color: var(--text) !important;
    border: 1px solid #B7E85C !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    padding: 0.55rem 1.35rem !important;
}
.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="baseButton-primary"]:hover {
    background-color: var(--accent-hover) !important;
}

div[data-testid="stHorizontalBlock"] > div:nth-child(1) .stDownloadButton > button {
    background: #1E293B !important;
    color: #F8FAFC !important;
    border: 1.5px solid #0F172A !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
}
div[data-testid="stHorizontalBlock"] > div:nth-child(2) .stDownloadButton > button {
    background: var(--excel) !important;
    color: #FFFFFF !important;
    border: 1.5px solid var(--excel-hover) !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
}

.stTabs [data-baseweb="tab-list"] { border-bottom: 1px solid var(--border); }
.stTabs [data-baseweb="tab"] { color: var(--text-muted); font-weight: 500; }
.stTabs [aria-selected="true"] {
    color: var(--text) !important;
    font-weight: 600;
    border-bottom: 2px solid var(--accent) !important;
}

.content-card {
    background: #F8FAFC;
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1rem 1.25rem;
    margin-bottom: 1rem;
}
.section-title {
    font-size: 1.05rem;
    font-weight: 600;
    color: var(--text);
    margin: 0 0 0.35rem 0;
}
.section-hint { color: var(--text-muted); font-size: 0.875rem; margin: 0; }
.results-placeholder {
    color: var(--text-muted);
    font-size: 0.9rem;
    text-align: center;
    padding: 2rem 1rem;
    border: 1.5px dashed var(--border);
    border-radius: 12px;
    background: #F8FAFC;
}

[data-testid="stTextArea"] textarea {
    background-color: #FFFFFF !important;
    border: 1.5px solid #94A3B8 !important;
    border-radius: 8px !important;
    color: var(--text) !important;
}
[data-testid="stTextArea"] label,
[data-testid="stFileUploader"] label {
    color: var(--text) !important;
    font-weight: 600 !important;
}
[data-testid="stFileUploader"] {
    background: #F8FAFC;
    border: 1.5px solid var(--border);
    border-radius: 10px;
    padding: 0.85rem;
}
[data-testid="stFileUploaderDropzone"] {
    background: #FFFFFF !important;
    border: 1.5px dashed #94A3B8 !important;
}

/* —— Results: expressive numbers (как в тёмном референсе) —— */
.result-card {
    border-radius: 14px;
    padding: 1.35rem 1.5rem 1.25rem;
    margin-bottom: 1rem;
    border: 1px solid transparent;
}
.result-card.pass { background: var(--pass-bg); border-color: #B5DF78; }
.result-card.fail { background: var(--fail-bg); border-color: #F0A8A8; }
.result-card.revision { background: var(--revision-bg); border-color: #E8C56A; }

.result-layout {
    display: flex;
    gap: 1.5rem;
    align-items: stretch;
    justify-content: space-between;
}
.result-main { flex: 1; min-width: 0; }
.result-hero {
    flex: 0 0 auto;
    min-width: 110px;
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    justify-content: flex-start;
    text-align: right;
    padding-left: 0.5rem;
}
.result-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.75rem;
    margin-bottom: 1.1rem;
}
.result-id {
    font-weight: 700;
    font-size: 1.05rem;
    color: var(--text);
    letter-spacing: -0.01em;
}
.badge {
    display: inline-block;
    padding: 0.3rem 0.7rem;
    border-radius: 6px;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.04em;
}
.badge.pass { background: var(--accent); color: var(--text); }
.badge.fail { background: #F87171; color: #7F1D1D; }
.badge.revision { background: #FCD34D; color: var(--revision-text); }

.metrics-row {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 1.25rem;
    margin-bottom: 1rem;
}
.metric {
    display: flex;
    flex-direction: column;
    gap: 0.2rem;
}
.metric-label {
    font-size: 0.68rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--text-muted);
    font-weight: 600;
}
.metric-num {
    font-size: 2.15rem;
    font-weight: 700;
    color: var(--text);
    line-height: 1;
    letter-spacing: -0.03em;
}
.metric-num span {
    font-size: 0.95rem;
    font-weight: 500;
    color: var(--text-muted);
    margin-left: 0.1rem;
}
.metric-bar {
    height: 5px;
    border-radius: 99px;
    background: rgba(15, 23, 42, 0.1);
    margin-top: 0.35rem;
    overflow: hidden;
}
.metric-bar > i {
    display: block;
    height: 100%;
    border-radius: 99px;
    background: linear-gradient(90deg, #64748B, #0F172A);
}
.result-card.pass .metric-bar > i {
    background: linear-gradient(90deg, #A8D94A, #65A30D);
}
.result-card.revision .metric-bar > i {
    background: linear-gradient(90deg, #FCD34D, #D97706);
}
.result-card.fail .metric-bar > i {
    background: linear-gradient(90deg, #FCA5A5, #DC2626);
}

.hero-label {
    font-size: 0.68rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--text-muted);
    font-weight: 600;
    margin-bottom: 0.2rem;
}
.hero-num {
    font-size: 3.75rem;
    font-weight: 700;
    color: var(--text);
    line-height: 0.92;
    letter-spacing: -0.05em;
}

.feedback-text {
    font-size: 0.92rem;
    color: var(--text);
    line-height: 1.5;
    margin: 0;
    opacity: 0.92;
}

/* Expander заметнее */
div[data-testid="stExpander"] {
    background: #F1F5F9;
    border: 1px solid var(--border) !important;
    border-radius: 8px;
    margin-top: 0.35rem;
}
div[data-testid="stExpander"] summary,
div[data-testid="stExpander"] p {
    font-weight: 600 !important;
    color: var(--text) !important;
}

#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header[data-testid="stHeader"] {
    background: transparent !important;
}
[data-testid="stToolbar"] { display: none !important; }

/* Нативная кнопка сайдбара, если Streamlit её рисует */
[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="stExpandSidebarButton"] {
    display: flex !important;
    visibility: visible !important;
    opacity: 1 !important;
    z-index: 999999 !important;
}

@media (max-width: 720px) {
    .result-layout { flex-direction: column; }
    .result-hero { align-items: flex-start; text-align: left; }
    .hero-num { font-size: 3rem; }
    .metrics-row { grid-template-columns: 1fr; gap: 0.85rem; }
}
</style>
""",
    unsafe_allow_html=True,
)


def _render_sidebar_controls(key_prefix: str) -> str:
    st.markdown('<p class="sidebar-label">О продукте</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="sidebar-about">'
        "Проверяет креативы на соответствие брифу: бренд, ограничения и ясность сообщения. "
        "Подходит для быстрой приёмки перед запуском."
        "</p>",
        unsafe_allow_html=True,
    )
    st.markdown('<p class="sidebar-label">Модель</p>', unsafe_allow_html=True)
    idx = (
        MODELS.index(st.session_state.model_option)
        if st.session_state.model_option in MODELS
        else 0
    )
    choice = st.selectbox(
        "Модель",
        MODELS,
        index=idx,
        label_visibility="collapsed",
        key=f"{key_prefix}_model",
    )
    st.session_state.model_option = choice
    st.markdown(
        f'<p class="sidebar-meta">Инференс: Ollama · {choice}</p>',
        unsafe_allow_html=True,
    )
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<p class="sidebar-label">Статус</p>', unsafe_allow_html=True)
    st.markdown(
        '<div class="status-ready"><span class="status-dot"></span>готов</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<p class="sidebar-meta">{datetime.now().strftime("%d.%m.%Y")}</p>',
        unsafe_allow_html=True,
    )
    return choice


with st.sidebar:
    model_option = _render_sidebar_controls("sidebar")

# Явная кнопка «☰» — открывает сайдбар через JS (нативный контрол часто пропадает)
components.html(
    """
<div style="font-family: 'DM Sans', sans-serif;">
  <button id="open-sb" style="
    display:inline-flex;align-items:center;gap:8px;
    height:40px;padding:0 14px;border-radius:8px;
    border:1.5px solid #B8C4D6;background:#fff;color:#0F172A;
    font-weight:600;font-size:14px;cursor:pointer;
    box-shadow:0 1px 3px rgba(15,23,42,.08);
  ">☰ Меню</button>
</div>
<script>
(function() {
  const btn = document.getElementById('open-sb');
  if (!btn) return;
  btn.addEventListener('click', function() {
    const doc = window.parent.document;
    const selectors = [
      '[data-testid="stSidebarCollapsedControl"]',
      '[data-testid="collapsedControl"]',
      '[data-testid="stExpandSidebarButton"]',
      'button[kind="header"]',
      'button[kind="headerNoPadding"]',
      '[data-testid="stBaseButton-header"]',
      '[data-testid="stBaseButton-headerNoPadding"]'
    ];
    for (const sel of selectors) {
      const el = doc.querySelector(sel);
      if (el) { el.click(); return; }
    }
    const section = doc.querySelector('section[data-testid="stSidebar"]');
    if (section) {
      section.style.transform = 'none';
      section.style.visibility = 'visible';
      section.style.display = 'block';
      section.style.minWidth = '21rem';
      section.style.width = '21rem';
      section.setAttribute('aria-expanded', 'true');
    }
  });
})();
</script>
""",
    height=52,
)

# Дубль настроек в popover — если сайдбар снова скроется
hdr_l, hdr_r = st.columns([0.82, 0.18])
with hdr_l:
    st.markdown(
        """
<div class="app-header"><h1>Creative Audit</h1></div>
<p class="app-subtitle">Проверка креативов на соответствие брифу</p>
""",
        unsafe_allow_html=True,
    )
with hdr_r:
    with st.popover("☰ Настройки"):
        model_option = _render_sidebar_controls("popover")


def _verdict_class(verdict: str) -> str:
    if verdict == "PASS":
        return "pass"
    if verdict == "FAIL":
        return "fail"
    return "revision"


def _verdict_label(verdict: str) -> str:
    if verdict == "NEEDS_REVISION":
        return "NEEDS REVISION"
    return verdict


def _fmt_score(value) -> str:
    try:
        return f"{float(value):.1f}"
    except (TypeError, ValueError):
        return str(value)


def display_results(results: EvaluationResponse):
    for res in results.results:
        vclass = _verdict_class(res.verdict)
        label = _verdict_label(res.verdict)
        ba, cc, mc = res.brand_alignment, res.constraint_compliance, res.message_clarity
        st.markdown(
            f"""
<div class="result-card {vclass}">
  <div class="result-layout">
    <div class="result-main">
      <div class="result-top">
        <span class="result-id">{res.creative_id}</span>
        <span class="badge {vclass}">{label}</span>
      </div>
      <div class="metrics-row">
        <div class="metric">
          <span class="metric-label">Бренд</span>
          <div class="metric-num">{ba}<span>/10</span></div>
          <div class="metric-bar"><i style="width:{ba * 10}%"></i></div>
        </div>
        <div class="metric">
          <span class="metric-label">Ограничения</span>
          <div class="metric-num">{cc}<span>/10</span></div>
          <div class="metric-bar"><i style="width:{cc * 10}%"></i></div>
        </div>
        <div class="metric">
          <span class="metric-label">Ясность</span>
          <div class="metric-num">{mc}<span>/10</span></div>
          <div class="metric-bar"><i style="width:{mc * 10}%"></i></div>
        </div>
      </div>
      <p class="feedback-text">{res.feedback}</p>
    </div>
    <div class="result-hero">
      <span class="hero-label">Балл</span>
      <div class="hero-num">{_fmt_score(res.total_score)}</div>
    </div>
  </div>
</div>
""",
            unsafe_allow_html=True,
        )
        with st.expander("Исходный JSON"):
            st.json(res.model_dump())


tab1, tab2, tab3 = st.tabs(["Загрузка файлов", "Тестовый пример", "Свободный ввод"])

with tab1:
    st.markdown(
        """
<div class="content-card">
  <p class="section-title">Загрузка файлов</p>
  <p class="section-hint">Загрузите JSON-файлы брифа и креативов</p>
</div>
""",
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)

    with col1:
        brief_file = st.file_uploader("Бриф (JSON)", type=["json"], key="brief_uploader")
        brief_data = None
        if brief_file:
            try:
                brief_data = json.load(brief_file)
                st.success("Бриф загружен")
            except json.JSONDecodeError:
                st.error("Невалидный JSON в файле брифа")

    with col2:
        creatives_file = st.file_uploader(
            "Креативы (JSON)", type=["json"], key="creatives_uploader"
        )
        creatives_data = None
        if creatives_file:
            try:
                creatives_data = json.load(creatives_file)
                st.success(f"Креативы загружены: {len(creatives_data)} шт.")
            except json.JSONDecodeError:
                st.error("Невалидный JSON в файле креативов")
            except TypeError:
                st.error("Файл креативов должен быть JSON-массивом")

    if st.button("Запустить проверку", type="primary", key="run_upload"):
        if brief_data and creatives_data:
            with st.spinner("Проверяем креативы…"):
                try:
                    results = evaluate_creatives(
                        brief_data, creatives_data, model_name=model_option
                    )
                    st.session_state["results"] = results
                    st.rerun()
                except ConnectionError as e:
                    st.error(f"Ошибка соединения с Ollama: {e}")
                except Exception as e:
                    st.error(f"Ошибка: {e}")
        else:
            st.warning("Загрузите оба файла перед запуском.")

with tab2:
    st.markdown(
        """
<div class="content-card">
  <p class="section-title">Тестовый пример</p>
  <p class="section-hint">Готовые данные из проекта — бриф и креативы из data/raw/</p>
</div>
""",
        unsafe_allow_html=True,
    )

    BASE_DIR = Path(__file__).parent.parent
    try:
        with open(BASE_DIR / "data" / "raw" / "sample_brief.json", "r", encoding="utf-8") as f:
            default_brief = json.load(f)
        with open(
            BASE_DIR / "data" / "raw" / "sample_creatives.json", "r", encoding="utf-8"
        ) as f:
            default_creatives = json.load(f)
        st.caption(
            f"Бриф и {len(default_creatives)} креативов готовы к проверке."
        )
    except FileNotFoundError:
        st.error("Не найдены тестовые данные в папке data/raw/")
        default_brief, default_creatives = {}, []

    if st.button("Запустить проверку", type="primary", key="run_sample"):
        with st.spinner("Проверяем креативы…"):
            try:
                results = evaluate_creatives(
                    default_brief, default_creatives, model_name=model_option
                )
                st.session_state["results"] = results
                st.rerun()
            except ConnectionError as e:
                st.error(f"Ошибка соединения: {e}")
            except Exception as e:
                st.error(f"Ошибка: {e}")

with tab3:
    st.markdown(
        """
<div class="content-card">
  <p class="section-title">Свободный ввод</p>
  <p class="section-hint">Вставьте текст технического задания и описания креативов. Каждый креатив — с новой строки.</p>
</div>
""",
        unsafe_allow_html=True,
    )

    raw_brief_text = st.text_area(
        "Техническое задание",
        height=150,
        placeholder="Нам нужен баннер. Цель — привлечь зумеров. Главное сообщение: доставка за 15 минут. Не использовать стоковые фото. Цвета: зелёный и белый.",
    )

    raw_creatives_text = st.text_area(
        "Описания креативов",
        height=150,
        placeholder="Креатив 1: Зелёный фон, надпись «15 минут», фото реального курьера.\nКреатив 2: Белый фон, стоковое фото семьи, текст «Мы любим вас».",
    )

    if st.button("Структурировать и проверить", type="primary", key="run_raw"):
        if raw_brief_text.strip() and raw_creatives_text.strip():
            with st.spinner("Структурируем текст…"):
                try:
                    structured_brief, structured_creatives = preprocess_raw_input(
                        raw_brief_text, raw_creatives_text, model_name=model_option
                    )

                    with st.expander("Извлечённая структура", expanded=True):
                        st.json(
                            {"brief": structured_brief, "creatives": structured_creatives}
                        )

                    with st.spinner("Проверяем креативы…"):
                        results = evaluate_creatives(
                            structured_brief,
                            structured_creatives,
                            model_name=model_option,
                        )
                        st.session_state["results"] = results
                        st.rerun()

                except ValueError as e:
                    st.error(f"Ошибка структурирования: {e}")
                except ConnectionError as e:
                    st.error(f"Ошибка соединения с Ollama: {e}")
                except Exception as e:
                    st.error(f"Ошибка: {e}")
        else:
            st.warning("Заполните оба текстовых поля.")

if "results" in st.session_state:
    st.markdown("---")
    st.markdown('<p class="section-title">Результаты</p>', unsafe_allow_html=True)
    display_results(st.session_state["results"])

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        '<p class="section-title" style="font-size:0.95rem;">Экспорт</p>',
        unsafe_allow_html=True,
    )

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    base_filename = f"evaluation_results_{timestamp}"

    col1, col2 = st.columns(2)

    with col1:
        json_data = st.session_state["results"].model_dump_json(
            indent=2, ensure_ascii=False
        )
        st.download_button(
            label="Скачать JSON",
            data=json_data,
            file_name=f"{base_filename}.json",
            mime="application/json",
            use_container_width=True,
            key="dl_json",
        )

    with col2:
        results_list = [r.model_dump() for r in st.session_state["results"].results]
        df = pd.DataFrame(results_list)

        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Results")

        st.download_button(
            label="Скачать Excel",
            data=output.getvalue(),
            file_name=f"{base_filename}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            key="dl_excel",
        )
else:
    st.markdown(
        '<div class="results-placeholder">Результаты появятся здесь</div>',
        unsafe_allow_html=True,
    )
