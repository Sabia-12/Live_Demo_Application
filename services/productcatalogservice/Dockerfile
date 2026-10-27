FROM python:3.14-slim

WORKDIR /app

# Install iproute2 for network fault simulation (tc/netem) and curl for healthchecks
RUN apt-get update && apt-get install -y --no-install-recommends \
    iproute2 \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY services/productcatalogservice/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy shared library and service code
COPY shared /app/shared
COPY services/productcatalogservice /app

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8082"]

