#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_Sensor.h>
#include <Adafruit_BME280.h>

constexpr int SDA_PIN = 41;
constexpr int SCL_PIN = 42;
constexpr uint8_t SENSOR_I2C_ADDRESS = 0x76;

Adafruit_BME280 bme;

void setup()
{
    Serial.begin(115200);
    delay(2000);

    Serial.println();
    Serial.println("============================");
    Serial.println("   DEMSYS SENSOR NODE");
    Serial.println("============================");

    // Start our I2C bus
    Wire.begin(SDA_PIN, SCL_PIN);

    Serial.println("Initializing BME280...");

    if (!bme.begin(SENSOR_I2C_ADDRESS, &Wire))
    {
        Serial.println("ERROR: BME280 initialization failed.");
        Serial.println("Sensor was previously detected at 0x76.");
        Serial.println("Check wiring and sensor type.");

        while (true)
        {
            delay(1000);
        }
    }

    Serial.println("BME280 initialized successfully.");
    Serial.println();
}

void loop()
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
    Serial.println();

    delay(5000);
}