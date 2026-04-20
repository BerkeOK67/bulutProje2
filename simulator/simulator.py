# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
"""
simulator.py — IoT Sensör Simülatörü
=====================================
3 sanal sensör (sensor-01, sensor-02, sensor-03) her 2 saniyede bir
sıcaklık / nem / basınç verisi üretir ve WebSocket sunucusuna gönderir.
"""

import asyncio
import websockets
import json
import boto3
import os
import random
import time
from pathlib import Path
from dotenv import load_dotenv

# .env dosyasini script'in ust dizininden yukle (bulutProje2/.env)
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

# Simüle edilecek sensör isimleri
SENSORS = ["sensor-01", "sensor-02", "sensor-03"]

# WebSocket sunucu adresi
SERVER_URL = "ws://localhost:8765"

# Veri üretme aralığı (saniye)
INTERVAL = 2


def generate_sensor_data(sensor_id: str) -> dict:
    """Verilen sensör için rasgele IoT verisi üretir."""
    # Zaman zaman normal dışı değer üret (anomali simülasyonu)
    anomaly = random.random() < 0.1  # %10 ihtimalle anomali

    return {
        "deviceId": sensor_id,
        "timestamp": int(time.time() * 1000),  # ms cinsinden Unix timestamp
        "temperature": round(random.uniform(76, 90) if anomaly else random.uniform(20, 74), 2),
        "humidity":    round(random.uniform(86, 99) if anomaly else random.uniform(30, 84), 2),
        "pressure":    round(random.uniform(1000, 1050), 2),
        "location":    f"Fabrika-A / Hat-{SENSORS.index(sensor_id) + 1}"
    }


async def run_simulator():
    """WebSocket sunucusuna bağlanır ve sürekli veri gönderir."""
    print(f"[SİMÜLATÖR] Bağlanılıyor: {SERVER_URL}")

    while True:
        try:
            async with websockets.connect(SERVER_URL) as ws:
                print("[SİMÜLATÖR] Bağlantı kuruldu. Veri gönderimi başlıyor...\n")

                # Once rol bildir
                await ws.send(json.dumps({"role": "producer"}))
                print("[SIMULATOR] Rol bildirimi gonderildi: producer")

                while True:
                    for sensor_id in SENSORS:
                        data = generate_sensor_data(sensor_id)
                        await ws.send(json.dumps(data))

                        alert_tag = "[ALERT]" if data["temperature"] > 75 or data["humidity"] > 85 else "[ OK ]"
                        print(
                            f"[{sensor_id}] {alert_tag}  "
                            f"Temp: {data['temperature']}C  "
                            f"Nem: {data['humidity']}%  "
                            f"Basinc: {data['pressure']} hPa"
                        )

                    await asyncio.sleep(INTERVAL)

        except OSError:
            print("[SERVER] Baglanti hatasi. 3 sn sonra tekrar denenecek...")
            await asyncio.sleep(3)
        except websockets.exceptions.ConnectionClosedError:
            print("[SIMULATOR] Baglanti koptu. Yeniden baglaniliyor...")
            await asyncio.sleep(2)


if __name__ == "__main__":
    asyncio.run(run_simulator())
