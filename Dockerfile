FROM python:3.12-slim

WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src
# Les paquets app/ et collector/ sont dans src/.
ENV PYTHONPATH=/srv/src

# Render, Hugging Face, etc. imposent leur port via $PORT.
EXPOSE 8000
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips="*"
