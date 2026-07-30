#!/usr/bin/env bash
set -euo pipefail

API_URL="${API_URL:-http://localhost:8000}"
GRAFANA_URL="${GRAFANA_URL:-http://localhost:3000}"
TEST_TOPIC="${TEST_TOPIC:-demsys/verify/ping}"
TELEMETRY_TOPIC="${TELEMETRY_TOPIC:-demsys/sensors/garden-node-001/telemetry}"

echo "Checking API health..."
curl -fsS "$API_URL/health" >/dev/null

echo "Checking Grafana..."
curl -fsS "$GRAFANA_URL/api/health" >/dev/null

echo "Checking MQTT publish/subscribe..."
docker compose exec -T mqtt sh -c "mosquitto_sub -h localhost -t '$TEST_TOPIC' -C 1 -W 5 >/tmp/demsys-mqtt-test.out & pid=\$!; sleep 1; mosquitto_pub -h localhost -t '$TEST_TOPIC' -m ok; wait \$pid"

echo "Publishing one simulated telemetry packet..."
docker compose exec -T mqtt mosquitto_pub -h localhost -t "$TELEMETRY_TOPIC" -m '{"schema_version":1,"node_id":"garden-node-001","sequence":9001,"timestamp":"2026-07-30T02:15:00Z","latitude":41.8240,"longitude":-71.4128,"battery_voltage":3.91,"readings":{"air_temperature_c":27.4,"air_humidity_pct":68.2}}'

echo "Waiting for ingestion..."
sleep 3

echo "Checking stored readings..."
curl -fsS "$API_URL/api/v1/readings?limit=10" | grep -q "garden-node-001"

echo "Stack verification complete."
