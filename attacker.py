import requests
import time


target_device_id = input("Enter device ID to attack: ").strip()

if not target_device_id:
    target_device_id = "device_1"

print(f"Starting attack on {target_device_id}...")

while True:
    data = {
        "device_id": target_device_id,
        "data": "malicious_activity",
    }

    try:
        requests.post("http://127.0.0.1:5000/data", json=data, timeout=5)
        print(f"Attacker sending data to {target_device_id}...")
    except Exception:
        print("Server not running")

    time.sleep(1)
