import requests
import time
import random

device_id = "device_1"

while True:
    data = {
        "device_id": device_id,
        "temperature": random.randint(20, 30),
        "status": "normal"
    }

    try:
        response = requests.post("http://127.0.0.1:5000/data", json=data)
        print(f"Sent: {data}")
    except:
        print("Server not running")

    time.sleep(5)