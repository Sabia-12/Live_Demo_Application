import argparse
import time
import requests
from fault_runner import current_iso, log_fault_event

SERVICE_PORTS = {
    "frontend": 8080,
    "cartservice": 8081,
    "productcatalogservice": 8082,
    "currencyservice": 8083,
    "checkoutservice": 8084,
    "recommendationservice": 8085,
    "paymentservice": 8086,
    "shippingservice": 8087,
    "emailservice": 8088,
    "adservice": 8089,
}


def main():
    parser = argparse.ArgumentParser(description="Inject CPU burn fault into a service.")
    parser.add_argument("--service", default="checkoutservice", choices=list(SERVICE_PORTS.keys()))
    parser.add_argument("--duration", type=int, default=30, help="Duration in seconds")
    args = parser.parse_args()

    port = SERVICE_PORTS[args.service]
    url = f"http://localhost:{port}/admin/fault"

    t_start = current_iso()
    print(f"Injecting CPU burn on {args.service} for {args.duration}s...")
    try:
        resp = requests.post(
            url,
            json={"cpu_burn": True, "cpu_duration_s": args.duration},
            timeout=5,
        )
        print("Response:", resp.json())
        time.sleep(args.duration)
    finally:
        # Stop CPU burn
        try:
            requests.post(url, json={"cpu_burn": False}, timeout=5)
        except Exception:
            pass
        t_end = current_iso()
        log_fault_event(
            timestamp_start=t_start,
            timestamp_end=t_end,
            fault_type="cpu",
            target_service=args.service,
            parameters={"duration_s": args.duration},
            description=f"CPU burn stress on {args.service} for {args.duration}s",
        )
        print(f"[OK] CPU fault finished on {args.service}.")


if __name__ == "__main__":
    main()

