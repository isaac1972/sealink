FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SEALINK_DATA_DIR=/data \
    SEALINK_BASE_URL=http://localhost:8000

WORKDIR /app
COPY pyproject.toml ./
COPY app ./app
RUN pip install --no-cache-dir . \
    && useradd --system --uid 10001 --home /app sealink \
    && mkdir -p /data && chown sealink:sealink /data
USER sealink

VOLUME ["/data"]
EXPOSE 8000

# keep-alive slightly above the gateway's 300 s uplink interval so the TLS
# connection is reused instead of re-negotiated for every batch
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", \
     "--timeout-keep-alive", "330", "--no-access-log"]
