# DEMSYS

DEMSYS is an environmental monitoring system moving toward physical ESP32 sensor nodes, LoRa telemetry, a Raspberry Pi gateway, MQTT ingestion, local storage, and dashboard/API visibility.

This repository now separates the gateway/backend work from embedded firmware:

- [`demsys-gateway`](demsys-gateway): Raspberry Pi gateway MVP, FastAPI backend, MQTT broker integration, SQLite storage, Grafana provisioning, and mock telemetry publisher.
- [`firmware/sensor-node`](firmware/sensor-node): PlatformIO firmware for the first physical Heltec ESP32-S3 sensor node.

The gateway currently remains testable without radios through the mock MQTT publisher documented in [`demsys-gateway/README.md`](demsys-gateway/README.md). The physical node bring-up documented below is the milestone where DEMSYS moved from mock/backend telemetry testing to a functioning environmental sensor node producing real BME280 measurements.

## Sensor Node Firmware / Hardware Development

DEMSYS has successfully brought up the first physical sensor-node proof of concept.

Current hardware:

- Heltec WiFi LoRa 32 V3 / HTIT-WB32LAF
- ESP32-S3 MCU
- Integrated SX1262 LoRa radio
- BME280 environmental sensor
- BH1750 ambient light sensor available but not yet integrated
- Waveshare E22-900T22S / SX126x radio available for future Raspberry Pi gateway integration

Development environment:

- VS Code
- PlatformIO
- C++
- Arduino ESP32 framework
- Adafruit BME280 library

Current working status:

- `firmware/sensor-node/` is a PlatformIO project.
- PlatformIO is configured for `platform = espressif32`, `board = heltec_wifi_lora_32_V3`, `framework = arduino`, and `monitor_speed = 115200`.
- Windows CP210x USB-to-UART driver installed.
- USB serial communication with the Heltec board verified.
- Firmware successfully compiled and flashed to the ESP32-S3.
- Serial output from the physical board verified.
- BME280 connected and detected over I2C.
- Live temperature, relative humidity, and atmospheric pressure readings verified continuously through the PlatformIO serial monitor at 115200 baud.

Current I2C configuration:

- SDA: GPIO 41
- SCL: GPIO 42
- BME280 address: `0x76`

Current physical data path:

```text
BME280
  -> I2C
  -> Heltec ESP32-S3
  -> USB serial
  -> PlatformIO monitor
```

Next milestones:

1. Integrate the BH1750 ambient light sensor on the existing I2C bus.
2. Define a structured DEMSYS telemetry payload.
3. Enable the Heltec SX1262 LoRa radio.
4. Transmit sensor telemetry over LoRa.
5. Receive LoRa telemetry with the Waveshare radio at the gateway.
6. Integrate the Waveshare receiver with the Raspberry Pi gateway.
7. Feed physical sensor telemetry into the existing MQTT/backend pipeline.
8. Add node identification, packet sequencing, authentication/integrity mechanisms, and error handling.
9. Investigate power optimization and deep sleep.
10. Begin range and field testing.
