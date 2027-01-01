FROM python:3.15-slim@sha256:0f67aa500f18586fe4e9bb124c4431661e28e5254fddab76027fc8b8fc751b8a AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/forensight
COPY backend/ ./backend/
COPY LICENSE ./LICENSE
RUN python -m pip install './backend[c2pa]' && useradd --create-home --uid 10001 forensight && mkdir -p /var/lib/forensight && chown forensight:forensight /var/lib/forensight
USER forensight
ENV FORENSIGHT_DATA_DIR=/var/lib/forensight
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=3)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]

FROM base AS ml
USER root
RUN python -m pip install 'torch>=2.6' --index-url https://download.pytorch.org/whl/cpu && python -m pip install './backend[ml]'
USER forensight
ENV HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1

FROM base AS runtime
