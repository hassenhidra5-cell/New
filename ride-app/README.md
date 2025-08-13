# Ride App (minimal)

A minimal ride request/accept/complete demo using Python's built-in HTTP server and static HTML.

## Run

```bash
python3 app.py
```

Then open `http://localhost:8000`.

## API

- `GET /api/rides`: List rides
- `POST /api/rides/request` JSON: `{ passengerName, origin, destination }`
- `POST /api/rides/accept` JSON: `{ rideId, driverName }`
- `POST /api/rides/complete` JSON: `{ rideId }`