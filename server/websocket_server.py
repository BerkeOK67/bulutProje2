# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
"""
websocket_server.py — WebSocket Sunucu
=======================================
Simülatörden gelen IoT verilerini alır:
  1. AWS Kinesis Data Streams'e iletir
  2. Bağlı dashboard istemcilerine broadcast eder
"""

import asyncio
import websockets
import json
import boto3
import os
from pathlib import Path
from dotenv import load_dotenv

# .env dosyasini script'in ust dizininden yukle (bulutProje2/.env)
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

# ─── Ayarlar ───────────────────────────────────────────────────────────────────
HOST = "localhost"
PORT = 8765

KINESIS_STREAM = os.getenv("KINESIS_STREAM_NAME", "iot-stream")
AWS_REGION     = os.getenv("AWS_REGION", "us-east-1")

# ─── AWS Kinesis İstemcisi ─────────────────────────────────────────────────────
kinesis = boto3.client(
    "kinesis",
    region_name=AWS_REGION,
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
)

# ─── Bağlı İstemciler ─────────────────────────────────────────────────────────
# Simülatörden gelen kayıtlar producer (PRODUCER), dashboard'lar consumer (CONSUMER)
PRODUCERS = set()   # veri gönderenler (simulator)
CONSUMERS = set()   # veri dinleyenler (dashboard)


async def handle_connection(websocket):
    """
    Bağlanan her istemciyi sınıflandır:
    - İlk mesajda 'role' alanı 'producer' ise simülatör
    - Aksi halde dashboard (consumer)
    """
    try:
        first_msg_raw = await websocket.recv()
        first_msg = json.loads(first_msg_raw)
    except Exception:
        return

    role = first_msg.get("role", "consumer")

    if role == "producer":
        # ── Simülatör bağlandı ──────────────────────────────────────────────
        PRODUCERS.add(websocket)
        print(f"[SERVER] [+] Simulatör baglandi. Toplam: {len(PRODUCERS)}")

        try:
            # İlk mesaj sadece handshake (role bildirimi), veri olarak isleme
            async for raw in websocket:
                await process_sensor_data(raw)
        finally:
            PRODUCERS.discard(websocket)
            print(f"[SERVER] [-] Simulatör ayrildi. Toplam: {len(PRODUCERS)}")

    else:
        # ── Dashboard bağlandı ──────────────────────────────────────────────
        CONSUMERS.add(websocket)
        print(f"[SERVER] [+] Dashboard baglandi. Toplam: {len(CONSUMERS)}")

        try:
            # Dashboard sadece dinler; keepalive için ping bekle
            await websocket.wait_closed()
        finally:
            CONSUMERS.discard(websocket)
            print(f"[SERVER] [-] Dashboard ayrildi. Toplam: {len(CONSUMERS)}")


async def process_sensor_data(raw: str):
    """Sensör verisini Kinesis'e gönder ve dashboard'lara yayınla."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        print("[SERVER] [!] JSON parse hatasi, mesaj atlandi.")
        return

    # 1. Kinesis'e gönder
    try:
        kinesis.put_record(
            StreamName=KINESIS_STREAM,
            Data=raw,
            PartitionKey=data.get("deviceId", "unknown"),
        )
        print(f"[KINESIS] OK Gonderildi: {data.get('deviceId')}  "
              f"Temp:{data.get('temperature')}C  Nem:{data.get('humidity')}%")
    except Exception as e:
        print(f"[KINESIS] HATA: {e}")

    # 2. Dashboard'lara broadcast et
    dead = set()
    for consumer in list(CONSUMERS):
        try:
            await consumer.send(raw)
        except websockets.exceptions.ConnectionClosed:
            dead.add(consumer)
    CONSUMERS.difference_update(dead)


async def main():
    print(f"[SERVER] WebSocket sunucu baslatildi: ws://{HOST}:{PORT}")
    print(f"[SERVER] Kinesis stream: {KINESIS_STREAM}  |  Bolge: {AWS_REGION}\n")

    async with websockets.serve(handle_connection, HOST, PORT):
        await asyncio.Future()  # Süresiz çalıştır


if __name__ == "__main__":
    asyncio.run(main())
