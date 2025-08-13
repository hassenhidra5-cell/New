import json
import sys
import urllib.request

BASE = "http://127.0.0.1:8000"


def http_get(path: str):
	with urllib.request.urlopen(BASE + path) as resp:
		return resp.getcode(), resp.read().decode("utf-8"), dict(resp.headers)


def http_post(path: str, payload: dict):
	data = json.dumps(payload).encode("utf-8")
	req = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": "application/json"}, method="POST")
	with urllib.request.urlopen(req) as resp:
		return resp.getcode(), resp.read().decode("utf-8"), dict(resp.headers)


code, body, _ = http_get("/api/rides")
print("GET /api/rides:", code, body)

code, body, _ = http_post("/api/rides/request", {"passengerName": "Alice", "origin": "Point A", "destination": "Point B"})
print("POST /api/rides/request:", code, body)
ride = json.loads(body)
ride_id = ride.get("id")

code, body, _ = http_post("/api/rides/accept", {"rideId": ride_id, "driverName": "Bob"})
print("POST /api/rides/accept:", code, body)

code, body, _ = http_post("/api/rides/complete", {"rideId": ride_id})
print("POST /api/rides/complete:", code, body)

code, body, _ = http_get("/api/rides")
print("GET /api/rides:", code, body)