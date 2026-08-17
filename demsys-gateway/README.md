# demsys-gateway

`demsys-gateway` is an MVP skeleton for a Raspberry Pi 4B environmental-monitoring gateway. It is designed to receive telemetry from ESP32 sensor nodes over LoRa later, publish sensor packets through MQTT, validate and store telemetry locally, expose readings through a FastAPI REST API, and prepare Grafana for local visualization.

The current project deliberately avoids hardware-specific LoRa code. A host-runnable mock publisher sends realistic MQTT telemetry so the local pipeline can be tested without radios.

## Current MVP Architecture

- FastAPI gateway service receives MQTT telemetry and exposes REST endpoints.
- Eclipse Mosquitto provides the local MQTT broker.
- SQLite stores validated telemetry locally through SQLAlchemy 2.x.
- Grafana is provisioned and ready for future dashboards.
- The mock receiver publishes simulated telemetry to MQTT.
- The real LoRa/SPI receiver remains a future host-side process for Raspberry Pi OS.

## Prerequisites

- Python 3.11 or newer
- Git
- Docker
- Docker Compose
- Bash for the helper scripts

No system packages are installed by this project. If Docker, Compose, or Python are missing, install them manually before running the stack.

## Local Setup

```bash
cd demsys-gateway
./scripts/bootstrap-dev.sh
```

The bootstrap script creates:

- `gateway/.venv`
- `receiver/.venv`
- `.env` copied from `.env.example` if missing

## Run With Docker Compose

```bash
make up
```

Service URLs:

- API: http://localhost:8000
- API health: http://localhost:8000/health
- Readings: http://localhost:8000/api/v1/readings
- Grafana: http://localhost:3000
- MQTT: localhost:1883

Stop the stack:

```bash
make down
```

## Run the Mock Publisher

In another terminal:

```bash
make mock
```

The mock publisher sends one packet every 10 seconds to:

```text
demsys/sensors/garden-node-001/telemetry
```

For host execution, `MQTT_HOST` defaults to `localhost` in the receiver package.
Set `DEMSYS_NODE_LATITUDE` and `DEMSYS_NODE_LONGITUDE` to control the coordinates included in each mock telemetry packet.

## Data Pipeline

The storage pipeline is centered on the MQTT topic boundary:

```text
radio receiver or mock publisher
  -> demsys/sensors/{node_id}/telemetry
  -> FastAPI MQTT subscriber
  -> validated telemetry_readings rows in SQLite
  -> /api/v1/readings queries
```

The API subscriber validates every JSON packet with the documented schema, records the MQTT topic, stores the gateway receive timestamp, and deduplicates retransmitted packets by `(node_id, sequence)`.

Readings can be queried with optional filters:

```bash
curl "http://localhost:8000/api/v1/readings?node_id=garden-node-001&limit=50"
curl "http://localhost:8000/api/v1/readings?sensor_after=2026-07-30T02:30:00Z&sort=asc"
```

Supported query parameters are `node_id`, `received_after`, `received_before`, `sensor_after`, `sensor_before`, `limit`, and `sort`.

## Tests and Quality Checks

```bash
make format
make lint
make typecheck
make test
```

`make verify` runs `scripts/verify-stack.sh` against a running Compose stack.

## Raspberry Pi Deployment Notes

The Docker images used here are official multi-architecture images suitable for ARM64 Raspberry Pi OS Lite 64-bit. The real LoRa receiver is intentionally not containerized yet because SPI/GPIO access is usually simpler and safer as a host-side process during early hardware bring-up.

See [docs/raspberry-pi-setup.md](docs/raspberry-pi-setup.md) for preparation notes.

## Current Security Limitations

- Mosquitto allows anonymous access for local development.
- Grafana credentials are example-only and must be changed before deployment.
- No TLS, MQTT authentication, or API authentication is implemented yet.
- Do not commit a real `.env` file or production secrets.

## Planned LoRa Integration

The future receiver should read LoRa packets from an SPI-connected radio module on the Raspberry Pi, validate packet framing, convert payloads into the documented telemetry schema, and publish to the same MQTT topic pattern already used by the mock publisher.
