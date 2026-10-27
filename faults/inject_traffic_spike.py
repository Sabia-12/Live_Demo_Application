import argparse
import subprocess
import time
from fault_runner import current_iso, log_fault_event


def main():
    parser = argparse.ArgumentParser(description="Trigger sudden traffic spike using Locust.")
    parser.add_argument("--users", type=int, default=30, help="Spike concurrent users")
    parser.add_argument("--spawn-rate", type=int, default=10, help="User spawn rate")
    parser.add_argument("--duration", type=int, default=30, help="Spike duration in seconds")
    args = parser.parse_args()

    t_start = current_iso()
    print(f"Triggering traffic spike with {args.users} users (spawn {args.spawn_rate}/s) for {args.duration}s...")

    # Run ephemeral locust instance targeting frontend
    cmd = [
        "docker", "run", "--rm", "--network", "shop-app_novamart-net",
        "shop-app-loadgenerator:latest",
        "locust", "-f", "locustfile.py",
        "--host=http://frontend:8080",
        "--headless",
        f"-u={args.users}",
        f"-r={args.spawn_rate}",
        f"-t={args.duration}s",
    ]
    try:
        subprocess.run(cmd, check=False)
    finally:
        t_end = current_iso()
        log_fault_event(
            timestamp_start=t_start,
            timestamp_end=t_end,
            fault_type="traffic_spike",
            target_service="frontend",
            parameters={"users": args.users, "spawn_rate": args.spawn_rate, "duration_s": args.duration},
            description=f"Traffic spike with {args.users} users for {args.duration}s",
        )
        print("[OK] Traffic spike injection completed.")


if __name__ == "__main__":
    main()

