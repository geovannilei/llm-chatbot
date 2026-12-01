FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/app/.cache/huggingface

WORKDIR /app

# CPU-only torch keeps the image small (the default PyPI wheel bundles CUDA).
COPY requirements.txt .
RUN pip install --no-cache-dir torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir -r requirements.txt

# Bake the model into the image so containers start without downloading it.
RUN python -c "from huggingface_hub import snapshot_download; snapshot_download('HuggingFaceTB/SmolLM2-360M-Instruct', allow_patterns=['*.json', '*.safetensors', '*.txt', '*.jinja'])"
ENV HF_HUB_OFFLINE=1

COPY app.py .
COPY templates/ templates/

EXPOSE 8000

# One worker so the model is loaded once and conversations stay in one process.
CMD ["gunicorn", "--workers", "1", "--threads", "4", "--timeout", "120", "--bind", "0.0.0.0:8000", "app:app"]
