cpp
#include <Wire.h>
#include <SPI.h>
#include <LoRa.h>
#include <DallasTemperature.h>
#include <OneWire.h>
#include <MPU6050.h>
#include <MAX30105.h>
#include <WiFi.h>

// Настройка пинов
#define SS_PIN 5
#define RST_PIN 14
#define DIO0_PIN 2
#define ONE_WIRE_BUS 4

// Инициализация датчиков
OneWire oneWire(ONE_WIRE_BUS);
DallasTemperature tempSensor(&oneWire);
MPU6050 mpu;
MAX30105 heartSensor;

// ID коровы (уникальный)
const char* cowId = "COW-001";

// Структура данных для отправки
struct CowData {
    char id[8];
    float temperature;
    float heartRate;
    float accelX;
    float accelY;
    float accelZ;
    float activityLevel;
    unsigned long timestamp;
};

void setup() {
    Serial.begin(115200);
    
    // Инициализация LoRa
    LoRa.setPins(SS_PIN, RST_PIN, DIO0_PIN);
    if (!LoRa.begin(868E6)) {  // 868 MHz для Европы
        Serial.println("LoRa init failed!");
        while (1);
    }
    LoRa.setSpreadingFactor(12);
    LoRa.setTxPower(20);
    
    // Инициализация датчиков
    tempSensor.begin();
    mpu.initialize();
    heartSensor.begin();
    
    Serial.println("Cow collar initialized");
}

void loop() {
    CowData data;
    strcpy(data.id, cowId);
    data.timestamp = millis();
    
    // Чтение температуры тела
    tempSensor.requestTemperatures();
    data.temperature = tempSensor.getTempCByIndex(0);
    
    // Чтение акселерометра
    int16_t ax, ay, az;
    mpu.getAcceleration(&ax, &ay, &az);
    data.accelX = ax / 16384.0;
    data.accelY = ay / 16384.0;
    data.accelZ = az / 16384.0;
    
    // Расчёт активности (сумма изменений ускорения)
    static float prevX = 0, prevY = 0, prevZ = 0;
    data.activityLevel = abs(data.accelX - prevX) + 
                        abs(data.accelY - prevY) + 
                        abs(data.accelZ - prevZ);
    prevX = data.accelX;
    prevY = data.accelY;
    prevZ = data.accelZ;
    
    // Чтение пульса (упрощённо)
    heartSensor.check();
    data.heartRate = heartSensor.getHeartRate();
    
    // Отправка данных по LoRa
    LoRa.beginPacket();
    LoRa.printf("%s,%.1f,%.1f,%.2f,%.2f,%.2f,%.2f,%lu",
                data.id,
                data.temperature,
                data.heartRate,
                data.accelX,
                data.accelY,
                data.accelZ,
                data.activityLevel,
                data.timestamp);
    LoRa.endPacket();
    
    Serial.println("Data sent");
    delay(30000);  // Отправка каждые 30 секунд
}
