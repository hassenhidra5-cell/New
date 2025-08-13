import json
import uuid
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from pathlib import Path

DATA_FILE = Path(__file__).parent / "data" / "rides.json"
lock = threading.Lock()

state = {
	"rides": []
}


def load_state() -> None:
	DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
	if DATA_FILE.exists():
		try:
			with DATA_FILE.open("r", encoding="utf-8") as f:
				loaded = json.load(f)
				if isinstance(loaded, dict) and "rides" in loaded:
					state["rides"] = loaded["rides"]
		except Exception:
			# Start with empty state on error
			state["rides"] = []


def save_state() -> None:
	with lock:
		with DATA_FILE.open("w", encoding="utf-8") as f:
			json.dump(state, f, ensure_ascii=False, indent=2)


class RideHandler(BaseHTTPRequestHandler):
	server_version = "RideServer/0.1"

	def _send_json(self, obj, status=200):
		encoded = json.dumps(obj).encode("utf-8")
		self.send_response(status)
		self.send_header("Content-Type", "application/json; charset=utf-8")
		self.send_header("Content-Length", str(len(encoded)))
		self.send_header("Access-Control-Allow-Origin", "*")
		self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
		self.send_header("Access-Control-Allow-Headers", "Content-Type")
		self.end_headers()
		self.wfile.write(encoded)

	def _send_text(self, text, status=200, content_type="text/plain; charset=utf-8"):
		encoded = text.encode("utf-8")
		self.send_response(status)
		self.send_header("Content-Type", content_type)
		self.send_header("Content-Length", str(len(encoded)))
		self.end_headers()
		self.wfile.write(encoded)

	def do_OPTIONS(self):
		self.send_response(204)
		self.send_header("Access-Control-Allow-Origin", "*")
		self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
		self.send_header("Access-Control-Allow-Headers", "Content-Type")
		self.end_headers()

	def do_GET(self):
		parsed = urlparse(self.path)
		if parsed.path == "/api/rides":
			self._send_json({"rides": state["rides"]})
			return
		if parsed.path == "/" or parsed.path == "/index.html":
			index_file = Path(__file__).parent / "public" / "index.html"
			if index_file.exists():
				self._send_text(index_file.read_text(encoding="utf-8"), 200, "text/html; charset=utf-8")
				return
			self._send_text("Ride app server running", 200)
			return
		self._send_text("Not found", 404)

	def do_POST(self):
		parsed = urlparse(self.path)
		length = int(self.headers.get("Content-Length", 0) or 0)
		body = self.rfile.read(length) if length > 0 else b"{}"
		try:
			payload = json.loads(body.decode("utf-8")) if body else {}
		except Exception:
			payload = {}

		if parsed.path == "/api/rides/request":
			return self._create_ride(payload)
		if parsed.path == "/api/rides/accept":
			return self._accept_ride(payload)
		if parsed.path == "/api/rides/complete":
			return self._complete_ride(payload)

		self._send_text("Not found", 404)

	def _create_ride(self, payload):
		passenger_name = (payload.get("passengerName") or "").strip()
		origin = (payload.get("origin") or "").strip()
		destination = (payload.get("destination") or "").strip()
		if not passenger_name or not origin or not destination:
			return self._send_json({"error": "Missing passengerName, origin or destination"}, 400)
		ride = {
			"id": str(uuid.uuid4()),
			"passengerName": passenger_name,
			"origin": origin,
			"destination": destination,
			"status": "requested",
			"driverName": None
		}
		with lock:
			state["rides"].append(ride)
		save_state()
		self._send_json(ride, 201)

	def _accept_ride(self, payload):
		ride_id = (payload.get("rideId") or "").strip()
		driver_name = (payload.get("driverName") or "").strip()
		if not ride_id or not driver_name:
			return self._send_json({"error": "Missing rideId or driverName"}, 400)
		with lock:
			for ride in state["rides"]:
				if ride["id"] == ride_id:
					if ride["status"] != "requested":
						return self._send_json({"error": "Ride not available"}, 409)
					ride["status"] = "accepted"
					ride["driverName"] = driver_name
					save_state()
					return self._send_json(ride, 200)
		return self._send_json({"error": "Ride not found"}, 404)

	def _complete_ride(self, payload):
		ride_id = (payload.get("rideId") or "").strip()
		if not ride_id:
			return self._send_json({"error": "Missing rideId"}, 400)
		with lock:
			for ride in state["rides"]:
				if ride["id"] == ride_id:
					if ride["status"] not in ("accepted", "requested"):
						return self._send_json({"error": "Invalid ride state"}, 409)
					ride["status"] = "completed"
					save_state()
					return self._send_json(ride, 200)
		return self._send_json({"error": "Ride not found"}, 404)


def run(host: str = "0.0.0.0", port: int = 8000):
	load_state()
	server = HTTPServer((host, port), RideHandler)
	print(f"Ride app listening at http://{host}:{port}")
	try:
		server.serve_forever()
	except KeyboardInterrupt:
		pass
	finally:
		server.server_close()


if __name__ == "__main__":
	run()