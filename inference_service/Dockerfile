FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=10001:10001 __init__.py api.py detector.py protocol.py /app/inference_service/
USER 10001:10001
EXPOSE 8091
CMD ["python", "-m", "uvicorn", "inference_service.api:app", "--host", "0.0.0.0", "--port", "8091", "--workers", "1", "--no-access-log"]
