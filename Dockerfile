FROM python:3.12-slim

WORKDIR /srv
# ffmpeg : conversion des notes vocales (moteur IA vocal).
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src
# Les paquets app/ et collector/ sont dans src/.
ENV PYTHONPATH=/srv/src

# Render, Hugging Face, etc. imposent leur port via $PORT.
EXPOSE 8000
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips="*"
