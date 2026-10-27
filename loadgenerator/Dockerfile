FROM python:3.14-slim

WORKDIR /loadgen

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY loadgenerator/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY loadgenerator/locustfile.py .

ENV FRONTEND_HOST=http://frontend:8080
ENV LOCUST_USERS=5
ENV LOCUST_SPAWN_RATE=1

# Expose web UI on 8090 and run headless autostart traffic by default
CMD ["locust", "-f", "locustfile.py", "--host=http://frontend:8080", "--web-port=8090", "--web-host=0.0.0.0", "--autostart", "--users=5", "--spawn-rate=1"]
