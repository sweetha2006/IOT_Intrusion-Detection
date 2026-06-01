import requests
import time
import random

device_id = "device_2"

while True:
    data = {
        "device_id": device_id,
        "humidity": random.randint(40, 60),
        "status": "normal"
    }

    try:
        response = requests.post("http://127.0.0.1:5000/data", json=data)
        print(f"Sent: {data}")
    except:
        print("Server not running")

    time.sleep(6)