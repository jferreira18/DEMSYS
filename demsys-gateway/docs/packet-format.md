# Telemetry Packet Format

Telemetry packets are UTF-8 JSON objects published to MQTT.

Example topic:

```text
demsys/sensors/garden-node-001/telemetry
```

Wildcard subscription used by the gateway:

```text
demsys/sensors/+/telemetry
```

## Version 1 Example

```json
{
  "schema_version": 1,
  "node_id": "garden-node-001",
  "sequence": 42,
  "timestamp": "2026-07-30T02:15:00Z",
  "latitude": 41.824,
  "longitude": -71.4128,
  "battery_voltage": 3.91,
  "readings": {
    "air_temperature_c": 27.4,
    "air_humidity_pct": 68.2,
    "soil_moisture_raw": 2380,
    "soil_temperature_c": 24.1,
    "light_lux": 18400
  }
}
```

## Fields

| Field | Type | Units | Required | Nullable | Notes |
| --- | --- | --- | --- | --- | --- |
| `schema_version` | integer | none | yes | no | Current version is `1`. |
| `node_id` | string | none | yes | no | Stable node identifier. Use letters, numbers, underscores, and hyphens. |
| `sequence` | integer | count | yes | no | Monotonic packet counter from the node. Must be zero or greater. |
| `timestamp` | string | UTC ISO 8601 | yes | no | Sensor-side timestamp. Naive timestamps are rejected. |
| `latitude` | number | decimal degrees | no | yes | Optional node latitude. Valid range is `-90` to `90`. |
| `longitude` | number | decimal degrees | no | yes | Optional node longitude. Valid range is `-180` to `180`. |
| `battery_voltage` | number | volts | yes | no | Must be greater than `0` and less than or equal to `6`. |
| `readings` | object | none | yes | no | Container for optional sensor measurements. |
| `readings.air_temperature_c` | number | degrees Celsius | no | yes | Optional air temperature. |
| `readings.air_humidity_pct` | number | percent relative humidity | no | yes | Optional; valid range is `0` to `100`. |
| `readings.soil_moisture_raw` | integer | ADC counts | no | yes | Optional raw soil moisture sensor value. |
| `readings.soil_temperature_c` | number | degrees Celsius | no | yes | Optional soil temperature. |
| `readings.light_lux` | number | lux | no | yes | Optional light level. |

Individual sensor values may be absent or `null`. Nodes do not need to report every measurement in every packet.
Coordinates may also be absent or `null` for nodes without known location metadata.

## Storage and Querying

Gateway storage maps each accepted packet to one `telemetry_readings` row. The gateway adds `received_at` and `mqtt_topic` during ingestion, while preserving the node-provided timestamp as `sensor_timestamp`.

The API deduplicates readings by `(node_id, sequence)`. If the radio receiver republishes the same packet after a retry, the existing database row is returned instead of inserting a second copy.

Stored readings are available through:

```text
GET /api/v1/readings
```

Useful query parameters:

| Parameter | Notes |
| --- | --- |
| `node_id` | Restrict results to one sensor node. |
| `received_after` / `received_before` | Filter by gateway ingestion time. |
| `sensor_after` / `sensor_before` | Filter by node-provided sensor timestamp. |
| `limit` | Return 1 to 1000 rows; default is 100. |
| `sort` | `desc` for newest first or `asc` for oldest first. |

## Versioning

The `schema_version` field allows the gateway to reject unknown packet shapes before storing them. Version `1` is the only supported schema in this MVP.
