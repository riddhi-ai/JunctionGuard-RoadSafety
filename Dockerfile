FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY software ./software
COPY web ./web
ENV PYTHONUNBUFFERED=1 JG_DEMO_ONLY=1
CMD ["sh","-c","exec python -m uvicorn software.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
