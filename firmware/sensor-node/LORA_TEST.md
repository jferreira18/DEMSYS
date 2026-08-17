# DEMSYS Sensor Node LoRa Test

## Preserved baseline

The BME280-only sensor node state was clean in git before the LoRa change:

- Commit: `aaa6c8b718dcac814955d0b9bae0074e67988414`
- Board: Heltec WiFi LoRa 32 V3 / ESP32-S3
- Sensor: BME280 on I2C address `0x76`
- I2C pins: SDA `GPIO 41`, SCL `GPIO 42`
- Serial monitor: `115200`
- BH1750: intentionally not integrated
- Gateway/MQTT: intentionally not connected in this milestone

## Heltec SX1262 pins

The onboard LoRa radio is configured through RadioLib with the Heltec V3 SX1262 pin map:

- NSS/CS: `GPIO 8`
- SCK: `GPIO 9`
- MOSI: `GPIO 10`
- MISO: `GPIO 11`
- RESET: `GPIO 12`
- BUSY: `GPIO 13`
- DIO1/IRQ: `GPIO 14`

These pins are separate from the BME280 I2C pins.

## Radio parameters

The first transmitter test sends the static packet `DEMSYS LORA TEST` about every 5 seconds.

- Frequency: `915.0 MHz`
- Bandwidth: `125.0 kHz`
- Spreading factor: `7`
- Coding rate: `4/5`
- Preamble length: `8 symbols`
- Sync word: `0x12` / RadioLib private SX126x sync word
- TX power: `10 dBm`
- Header mode: explicit
- CRC: enabled by RadioLib default
- TCXO voltage: `1.6 V`
- Regulator: DC-DC mode (`useRegulatorLDO = false`)

The Raspberry Pi / Waveshare receiver must be configured to compatible air settings before expecting packets to appear on its UART.

## Waveshare E22 receiver notes

The Waveshare/Ebyte E22-900T22S is a UART LoRa module, not a raw SPI SX1262 breakout. For the first receiver test:

- Prefer USB-to-UART if the Waveshare carrier exposes it cleanly.
- Put the E22 in normal transparent transmission mode for receive.
- Confirm jumper or mode-pin settings for `M0`, `M1`, `AUX`, `TXD`, `RXD`, `VCC`, and `GND` on the exact carrier board.
- Read the module registers before changing them.
- Match both sides on channel/frequency and the E22 air data setting as closely as possible.
- Do not connect this receiver path to MQTT until `RX: DEMSYS LORA TEST` is visible in a Raspberry Pi terminal.

Important caveat: E22 UART modules can add their own packet behavior and register abstractions. Passing bytes over UART is not the same thing as exposing a generic RadioLib-compatible SX1262 packet modem, so bench validation is required before assuming interoperability with the Heltec raw SX1262 transmitter.
