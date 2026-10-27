# ⚡ NovaMart — Online Shopping Microservices Application

NovaMart is a microservice-based e-commerce platform designed for telemetry collection, fault injection experiments, and root cause anomaly detection benchmarking (conforming to the RCAEval RE2 dataset specifications).

---

## 🏗️ Architecture

Comprises 10 Python FastAPI services, Redis cart cache, Prometheus, cAdvisor, Node Exporter, and a continuous Locust load generator:

- **frontend (`:8080`)**: Storefront UI (Jinja2 + CSS)
- **cartservice (`:8081`)**: Cart state management backed by Redis
- **productcatalogservice (`:8082`)**: Product database & search
- **currencyservice (`:8083`)**: Real-time currency conversions
- **checkoutservice (`:8084`)**: Coordinates multi-service checkout pipelines
- **recommendationservice (`:8085`)**: Recommends items
- **paymentservice (`:8086`)**: Mock transaction gateway
- **shippingservice (`:8087`)**: Shipping calculations & tracking
- **emailservice (`:8088`)**: Confirmation email dispatch
- **adservice (`:8089`)**: Contextual promotions
- **redis-cart (`:6379`)**: In-memory caching engine
- **loadgenerator (`:8090`)**: Locust continuous traffic simulator
- **prometheus (`:9090`)**: Metrics aggregation engine
- **cadvisor (`:8091`)**: Container resource telemetry
- **node-exporter (`:9100`)**: Host OS telemetry

---

## 🚀 Quickstart

### 1. Launch the Stack
```powershell
cd D:\MajorProject\shop-app
docker compose up -d --build
```

### 2. Verify Services
- **Storefront UI:** [http://localhost:8080](http://localhost:8080)
- **Prometheus Targets:** [http://localhost:9090/targets](http://localhost:9090/targets)
- **Locust Load Monitor:** [http://localhost:8090](http://localhost:8090)

### 3. Run Fault Injection Scripts
Scripts are located in `faults/`:
```powershell
python faults/inject_cpu.py --service checkoutservice --duration 30
python faults/inject_memory.py --service cartservice --leak-mb 80
python faults/inject_delay.py --service frontend --delay-ms 500
python faults/inject_kill.py --service cartservice
```
All executions automatically log to `faults/fault_log.jsonl`.
