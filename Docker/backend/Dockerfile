FROM python:3.11-slim

ARG HTTP_PROXY
ARG HTTPS_PROXY
ARG ALL_PROXY

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    fonts-wqy-microhei fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV DATA_DIR=/data
ENV MPLBACKEND=Agg

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
