# Téo on Google Cloud Run (D-68). The page is app.py (Gradio); Cloud Run sets PORT.
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOST=0.0.0.0 \
    EMPORIO_PROVIDER=gemini GRADIO_ANALYTICS_ENABLED=False
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# API keys come from Secret Manager at run time, never from the image.
CMD ["python", "app.py"]
