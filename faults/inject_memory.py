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
    parser = argparse.ArgumentParser(description="Inject Memory leak into a service.")
    parser.add_argument("--service", default="cartservice", choices=list(SERVICE_PORTS.keys()))
    parser.add_argument("--leak-mb", type=int, default=80, help="MB to allocate")
    parser.add_argument("--duration", type=int, default=30, help="Duration in seconds before cleanup")
    args = parser.parse_args()

    port = SERVICE_PORTS[args.service]
    url = f"http://localhost:{port}/admin/fault"

    t_start = current_iso()
    print(f"Injecting {args.leak_mb} MB memory allocation on {args.service}...")
    try:
        resp = requests.post(url, json={"leak_mb": args.leak_mb}, timeout=5)
        print("Response:", resp.json())
        time.sleep(args.duration)
    finally:
        # Free allocated memory
        try:
            requests.post(url, json={"leak_mb": -1}, timeout=5)
            print("Freed memory allocation.")
        except Exception:
            pass
        t_end = current_iso()
        log_fault_event(
            timestamp_start=t_start,
            timestamp_end=t_end,
            fault_type="memory",
            target_service=args.service,
            parameters={"leak_mb": args.leak_mb, "duration_s": args.duration},
            description=f"Memory leak stress on {args.service} ({args.leak_mb} MB for {args.duration}s)",
        )
        print(f"[OK] Memory fault finished on {args.service}.")


if __name__ == "__main__":
    main()

