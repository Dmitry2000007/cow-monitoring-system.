python
import serial
import time
import paho.mqtt.client as mqtt
import json
import re
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)

class LoRaGateway:
    def __init__(self, port='/dev/ttyUSB0', baudrate=115200):
        self.serial = serial.Serial(port, baudrate, timeout=1)
        self.mqtt_client = mqtt.Client()
        self.mqtt_client.connect("localhost", 1883, 60)
        self.mqtt_client.loop_start()
        logging.info("Gateway initialized")
    
    def parse_data(self, raw):
        """Парсинг данных, полученных по LoRa"""
        try:
            # Формат: COW-001,38.5,72.0,0.15,0.08,0.95,0.42,1234567
            parts = raw.strip().split(',')
            if len(parts) >= 8:
                return {
                    'cow_id': parts[0],
                    'temperature': float(parts[1]),
                    'heart_rate': float(parts[2]),
                    'accel_x': float(parts[3]),
                    'accel_y': float(parts[4]),
                    'accel_z': float(parts[5]),
                    'activity': float(parts[6]),
                    'timestamp': int(parts[7]),
                    'received_at': datetime.now().isoformat()
                }
        except Exception as e:
            logging.error(f"Parse error: {e}")
        return None
    
    def run(self):
        logging.info("Listening for LoRa data...")
        while True:
            if self.serial.in_waiting:
                line = self.serial.readline().decode('utf-8', errors='ignore')
                if line:
                    data = self.parse_data(line)
                    if data:
                        # Отправка в MQTT для дальнейшей обработки
                        self.mqtt_client.publish(
                            "farm/cows/data",
                            json.dumps(data)
                        )
                        logging.info(f"Received: {data['cow_id']} - T={data['temperature']}°C")
            time.sleep(0.1)

if __name__ == "__main__":
    gateway = LoRaGateway()
    gateway.run()
