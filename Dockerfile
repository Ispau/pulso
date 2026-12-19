FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY pulso ./pulso
COPY web ./web
ENV PULSO_DB=/data/pulso.db
RUN mkdir -p /data
EXPOSE 8000
CMD ["uvicorn", "pulso.api:app", "--host", "0.0.0.0", "--port", "8000"]
