FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements-geospatial.txt .
RUN pip install --no-cache-dir --timeout 120 --retries 10 -r requirements-geospatial.txt
# El código y los datos llegan montados desde docker-compose.
CMD ["python", "server/http_server.py", "--host", "0.0.0.0"]
