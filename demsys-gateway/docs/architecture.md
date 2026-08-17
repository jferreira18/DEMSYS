# Architecture

## Target Raspberry Pi Gateway

```mermaid
flowchart LR
    node[ESP32 environmental node] -->|LoRa packet| radio[LoRa radio]
    radio -->|SPI| receiver[Raspberry Pi receiver process]
    receiver -->|MQTT publish| mqtt[Eclipse Mosquitto]
    mqtt -->|MQTT subscribe| api[FastAPI gateway]
    api -->|SQLAlchemy| db[(SQLite local database)]
    api -->|REST API| grafana[Grafana dashboards]
```

## Current Development Setup

```mermaid
flowchart LR
    mock[Mock telemetry publisher] -->|MQTT publish| mqtt[Eclipse Mosquitto container]
    mqtt -->|MQTT subscribe| api[FastAPI container]
    api -->|SQLAlchemy| db[(SQLite named volume)]
    grafana[Grafana container] -->|future API/database datasource| api
```

## Notes

- The receiver package currently contains a mock publisher and a parser placeholder.
- The real LoRa/SPI receiver is expected to run on the Raspberry Pi host, outside Docker, during the hardware MVP phase.
- MQTT is the boundary between hardware ingestion and application storage.
- The gateway validates each MQTT packet, stores accepted readings in SQLite, and ignores duplicate `(node_id, sequence)` packets so radio retransmits are safe.
- SQLite keeps the gateway useful without internet access, while indexed node and timestamp columns support future local queries and dashboards.
