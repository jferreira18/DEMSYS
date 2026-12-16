#include <Arduino.h>
#include <Wire.h>
#include <SPI.h>
#include <RadioLib.h>
#include <Adafruit_Sensor.h>
#include <Adafruit_BME280.h>

constexpr int SDA_PIN = 41;
constexpr int SCL_PIN = 42;
constexpr uint8_t SENSOR_I2C_ADDRESS = 0x76;

constexpr int LORA_NSS_PIN = 8;
constexpr int LORA_SCK_PIN = 9;
constexpr int LORA_MOSI_PIN = 10;
constexpr int LORA_MISO_PIN = 11;
constexpr int LORA_RST_PIN = 12;
constexpr int LORA_BUSY_PIN = 13;
constexpr int LORA_DIO1_PIN = 14;

constexpr float LORA_FREQUENCY_MHZ = 915.125;
constexpr float LORA_BANDWIDTH_KHZ = 125.0;
constexpr uint8_t LORA_SPREADING_FACTOR = 7;
constexpr uint8_t LORA_CODING_RATE = 5;
constexpr uint8_t LORA_SYNC_WORD = RADIOLIB_SX126X_SYNC_WORD_PRIVATE;
constexpr int8_t LORA_TX_POWER_DBM = 10;
constexpr uint16_t LORA_PREAMBLE_LENGTH = 8;
constexpr float LORA_TCXO_VOLTAGE = 1.6;
constexpr bool LORA_USE_LDO_REGULATOR = false;

const char TEST_PACKET[] = "DEMSYS LORA TEST";

Adafruit_BME280 bme;
SX1262 radio = new Module(LORA_NSS_PIN, LORA_DIO1_PIN, LORA_RST_PIN, LORA_BUSY_PIN);

void halt()
{
    while (true)
    {
        delay(1000);
    }
}

void printRadioConfig()
{
    Serial.println("LoRa radio parameters:");
    Serial.print("  Frequency: ");
    Serial.print(LORA_FREQUENCY_MHZ, 3);
    Serial.println(" MHz");
    Serial.print("  Bandwidth: ");
    Serial.print(LORA_BANDWIDTH_KHZ, 1);
    Serial.println(" kHz");
    Serial.print("  Spreading factor: ");
    Serial.println(LORA_SPREADING_FACTOR);
    Serial.print("  Coding rate: 4/");
    Serial.println(LORA_CODING_RATE);
    Serial.print("  Preamble length: ");
    Serial.print(LORA_PREAMBLE_LENGTH);
    Serial.println(" symbols");
    Serial.print("  Sync word: 0x");
    Serial.println(LORA_SYNC_WORD, HEX);
    Serial.print("  TX power: ");
    Serial.print(LORA_TX_POWER_DBM);
    Serial.println(" dBm");
    Serial.println("  Header: explicit");
    Serial.println("  CRC: enabled by RadioLib default");
}

void initializeBme280()
{
    Wire.begin(SDA_PIN, SCL_PIN);

    Serial.println("Initializing BME280...");

    if (!bme.begin(SENSOR_I2C_ADDRESS, &Wire))
    {
        Serial.println("ERROR: BME280 initialization failed.");
        Serial.println("Sensor was previously detected at 0x76.");
        Serial.println("Check wiring and sensor type.");
        halt();
    }

    Serial.println("BME280 initialized successfully.");
}

void initializeLoRa()
{
    SPI.begin(LORA_SCK_PIN, LORA_MISO_PIN, LORA_MOSI_PIN, LORA_NSS_PIN);

    Serial.println("Initializing LoRa radio...");

    int16_t radioState = radio.begin(
        LORA_FREQUENCY_MHZ,
        LORA_BANDWIDTH_KHZ,
        LORA_SPREADING_FACTOR,
        LORA_CODING_RATE,
        LORA_SYNC_WORD,
        LORA_TX_POWER_DBM,
        LORA_PREAMBLE_LENGTH,
        LORA_TCXO_VOLTAGE,
        LORA_USE_LDO_REGULATOR);

    if (radioState != RADIOLIB_ERR_NONE)
    {
        Serial.print("ERROR: LoRa initialization failed, RadioLib code ");
        Serial.println(radioState);
        halt();
    }

    Serial.println("LoRa initialized successfully.");
    printRadioConfig();
}

void printTelemetry()
{
    float temperatureC = bme.readTemperature();
    float temperatureF = (temperatureC * 9.0 / 5.0) + 32.0;

    float humidity = bme.readHumidity();

    float pressurePa = bme.readPressure();
    float pressureHpa = pressurePa / 100.0;

    Serial.println("------ DEMSYS TELEMETRY ------");

    Serial.print("Temperature: ");
    Serial.print(temperatureF, 1);
    Serial.println(" F");

    Serial.print("Temperature: ");
    Serial.print(temperatureC, 1);
    Serial.println(" C");

    Serial.print("Humidity:    ");
    Serial.print(humidity, 1);
    Serial.println(" %");

    Serial.print("Pressure:    ");
    Serial.print(pressureHpa, 1);
    Serial.println(" hPa");

    Serial.println("------------------------------");
}

void transmitTestPacket()
{
    Serial.print("TX: ");
    Serial.println(TEST_PACKET);

    int16_t radioState = radio.transmit(TEST_PACKET);

    if (radioState == RADIOLIB_ERR_NONE)
    {
        Serial.println("TX complete");
    }
    else
    {
        Serial.print("ERROR: TX failed, RadioLib code ");
        Serial.println(radioState);
    }
}

void setup()
{
    Serial.begin(115200);
    delay(2000);

    Serial.println();
    Serial.println("============================");
    Serial.println("   DEMSYS SENSOR NODE");
    Serial.println("============================");

    initializeBme280();
    initializeLoRa();
    Serial.println();
}

void loop()
{
    printTelemetry();
    transmitTestPacket();
    Serial.println();

    delay(5000);
}
