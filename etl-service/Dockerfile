FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && addgroup --system etl \
    && adduser --system --ingroup etl etl \
    && mkdir -p /tmp/datamind-etl \
    && chown -R etl:etl /app /tmp/datamind-etl

COPY app ./app
USER etl

EXPOSE 8003
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8003"]
