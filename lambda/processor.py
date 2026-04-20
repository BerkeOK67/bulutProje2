"""
processor.py — AWS Lambda Fonksiyonu
======================================
AWS Kinesis Data Streams tarafından tetiklenir.
Her kayıt için:
  1. Base64 decode eder
  2. Anomali tespiti yapar (sıcaklık > 75°C veya nem > 85%)
  3. Firebase Firestore'a yazar

NOT: Bu dosyayı doğrudan çalıştırmazsın.
     AWS Lambda Console'a yüklemen gerekiyor.
     Kurulum adımları README.md'de.
"""

import json
import base64
import os
import firebase_admin
from firebase_admin import credentials, firestore

# ─── Firebase Başlatma ─────────────────────────────────────────────────────────
# Lambda ortam değişkeninden service account JSON'ını al
if not firebase_admin._apps:
    service_account_info = json.loads(os.environ["FIREBASE_SERVICE_ACCOUNT"])
    cred = credentials.Certificate(service_account_info)
    firebase_admin.initialize_app(cred)

db = firestore.client()

# ─── Eşik Değerleri ────────────────────────────────────────────────────────────
TEMP_THRESHOLD     = 75.0   # °C
HUMIDITY_THRESHOLD = 85.0   # %


def detect_anomaly(data: dict) -> tuple[bool, list[str]]:
    """Verinin anomali içerip içermediğini tespit eder."""
    reasons = []

    if data.get("temperature", 0) > TEMP_THRESHOLD:
        reasons.append(f"Yüksek sıcaklık: {data['temperature']}°C (eşik: {TEMP_THRESHOLD}°C)")

    if data.get("humidity", 0) > HUMIDITY_THRESHOLD:
        reasons.append(f"Yüksek nem: {data['humidity']}% (eşik: {HUMIDITY_THRESHOLD}%)")

    return len(reasons) > 0, reasons


def lambda_handler(event, context):
    """
    Kinesis tetikleyicisi tarafından çağrılan ana fonksiyon.
    event['Records'] listesi içindeki her kaydı işler.
    """
    processed = 0
    alerts    = 0

    for record in event.get("Records", []):
        try:
            # Kinesis verisi base64 olarak gelir — decode et
            raw_payload = base64.b64decode(record["kinesis"]["data"]).decode("utf-8")
            data        = json.loads(raw_payload)

            # Anomali tespiti
            is_alert, reasons = detect_anomaly(data)

            # Firestore'a yazılacak belge
            document = {
                **data,
                "alert":       is_alert,
                "alertReason": reasons,
                "processedAt": firestore.SERVER_TIMESTAMP,
            }

            # Koleksiyon: sensor_data / Belge: otomatik ID
            db.collection("sensor_data").add(document)

            status = "🚨 ALERT" if is_alert else "✅ OK"
            print(f"[LAMBDA] {status} — {data.get('deviceId')} — Temp: {data.get('temperature')}°C")

            processed += 1
            if is_alert:
                alerts += 1

        except Exception as e:
            print(f"[LAMBDA] ❌ Kayıt işleme hatası: {e}")

    print(f"[LAMBDA] Tamamlandı: {processed} kayıt işlendi, {alerts} alert")
    return {"statusCode": 200, "processed": processed, "alerts": alerts}
