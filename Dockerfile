FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --retries 10 --timeout 120 -r requirements.txt

COPY app ./app
COPY prompts ./prompts
COPY data ./data
COPY demo ./demo

EXPOSE 8501

CMD ["streamlit", "run", "demo/streamlit_app.py", "--server.address", "0.0.0.0", "--server.port", "8501", "--server.headless", "true"]