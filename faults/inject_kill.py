import argparse
import subprocess
import time
from fault_runner import current_iso, log_fault_event


def main():
    parser = argparse.ArgumentParser(description="Kill and restart a container.")
    parser.add_argument("--service", default="cartservice", help="Service/container name")
    parser.add_argument("--pause-s", type=int, default=15, help="Time to keep container stopped")
    args = parser.parse_args()

    container_name = f"novamart-{args.service}"

    t_start = current_iso()
    print(f"Killing container {container_name}...")
    subprocess.run(["docker", "stop", container_name], check=False)
    print(f"Container stopped. Pausing {args.pause_s}s...")
    time.sleep(args.pause_s)

    print(f"Restarting container {container_name}...")
    subprocess.run(["docker", "start", container_name], check=False)
    t_end = current_iso()

    log_fault_event(
        timestamp_start=t_start,
        timestamp_end=t_end,
        fault_type="kill",
        target_service=args.service,
        parameters={"pause_s": args.pause_s},
        description=f"Killed container {container_name} and restarted after {args.pause_s}s",
    )
    print(f"[OK] Container {container_name} restarted.")


if __name__ == "__main__":
    main()

