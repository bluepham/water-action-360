FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends espeak-ng git && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir vieneu fastapi "uvicorn[standard]" numpy
COPY ai-services/vieneu-tts/tts_service.py /app/tts_service.py
EXPOSE 8018
CMD ["python", "/app/tts_service.py"]
