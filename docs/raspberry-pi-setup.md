# Raspberry Pi Setup Notes

These are preparation notes for Raspberry Pi OS Lite 64-bit on a Raspberry Pi 4B. Do not run these hardware-specific steps on a regular development computer.

## Operating System

- Flash Raspberry Pi OS Lite 64-bit using Raspberry Pi Imager.
- Enable SSH before first boot if the device will run headless.
- Configure Wi-Fi credentials in Raspberry Pi Imager when using wireless networking.
- Set a strong user password or SSH key.

## Updates and Docker

Install Docker manually on the Raspberry Pi using Docker's official Raspberry Pi or Debian instructions. Confirm:

```bash
docker --version
docker compose version
```

The project does not install Docker automatically and does not use `sudo` in its helper scripts.

## SPI and LoRa Preparation

The future LoRa receiver will likely need SPI enabled:

```bash
sudo raspi-config
```

Then enable SPI under interface options and reboot. Confirm the SPI device appears under `/dev`, usually as `/dev/spidev0.0` or `/dev/spidev0.1`.

## Application Layout

A typical deployment path might be:

```bash
/opt/demsys-gateway
```

Keep the `.env` file outside version control and change all development passwords before deployment.

## Later systemd Configuration

Future work should add systemd units for:

- The Docker Compose gateway stack
- The host-side LoRa receiver process
- Log rotation and restart policy validation

The LoRa receiver should be started after the network and MQTT broker are available.

