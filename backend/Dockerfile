FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends espeak-ng libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir fastapi "uvicorn[standard]" sqlalchemy alembic "psycopg[binary]" pydantic python-multipart argon2-cffi bcrypt PyJWT opencv-python-headless numpy pillow reportlab openpyxl qrcode httpx edge-tts python-dotenv
COPY . /app
EXPOSE 8036
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8036"]
