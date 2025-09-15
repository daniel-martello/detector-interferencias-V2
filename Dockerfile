FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# --- Recibimos la ruta del requirements desde compose ---
ARG REQUIREMENTS_PATH=back/src/enacom/requirements.txt

# Copiamos SOLO el requirements para cachear la instalación
COPY ${REQUIREMENTS_PATH} /tmp/requirements.txt
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r /tmp/requirements.txt

# Copiamos el resto del proyecto
COPY . .

# Para imports estilo src
ENV PYTHONPATH="/app/back/src:${PYTHONPATH}"

EXPOSE 8000
CMD ["uvicorn", "enacom.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
