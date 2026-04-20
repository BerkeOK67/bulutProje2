# Proje 2 — Gerçek Zamanlı Veri Akışı ve İşleme

## 📡 Proje Özeti
WebSocket üzerinden simüle edilmiş IoT sensör verileri toplanmakta, AWS Kinesis aracılığıyla işlenmekte ve Firebase Firestore'da depolanmaktadır. Gerçek zamanlı web dashboard ile izlenim sağlanmaktadır.

## 🏗 Mimari

```
Python Simülatör  ──WebSocket──▶  WebSocket Sunucu  ──boto3──▶  AWS Kinesis
                                                                      │
                    Web Dashboard  ◀──WebSocket──  WebSocket Sunucu   │ trigger
                                                                      ▼
                    Firebase Firestore  ◀──firebase-admin──  AWS Lambda
```

## 🛠 Kullanılan Teknolojiler

| Katman | Teknoloji |
|---|---|
| Backend / Simülatör | Python 3.11+ |
| Protokol | WebSocket (`websockets` kütüphanesi) |
| Veri Akışı | AWS Kinesis Data Streams |
| Serverless İşleme | AWS Lambda (Python) |
| Veritabanı | Firebase Firestore |
| Frontend | HTML5 + Vanilla JS + Chart.js |

## 📁 Klasör Yapısı

```
bulutProje2/
├── simulator/
│   └── simulator.py          # Sensör verisi üretici
├── server/
│   └── websocket_server.py   # WebSocket + Kinesis entegrasyonu
├── lambda/
│   └── processor.py          # AWS Lambda fonksiyonu
├── dashboard/
│   ├── index.html            # Web arayüzü
│   └── app.js                # Chart.js + WebSocket mantığı
├── .env.example              # Ortam değişkeni şablonu
├── .gitignore
├── requirements.txt
└── README.md
```

## ⚙️ Kurulum

### 1. Python Ortamı
```bash
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

### 2. Ortam Değişkenleri
```bash
copy .env.example .env
# .env dosyasını kendi bilgilerinle doldur
```

### 3. AWS Kurulumu
1. [AWS Free Tier](https://aws.amazon.com/free/) hesabı oluştur
2. AWS CLI kur: `winget install Amazon.AWSCLI`
3. `aws configure` komutunu çalıştır (Access Key, Secret Key, Region: us-east-1)
4. Kinesis stream oluştur:
   ```bash
   aws kinesis create-stream --stream-name iot-stream --shard-count 1
   ```
5. Lambda fonksiyonu oluştur (AWS Console):
   - Runtime: Python 3.11
   - `lambda/processor.py` içeriğini yapıştır
   - `FIREBASE_SERVICE_ACCOUNT` ortam değişkenini ekle
   - Kinesis trigger ekle: `iot-stream` → batch size 10
6. Lambda'ya `firebase-admin` katmanı ekle (ARN yöntemine bak: [Serverless Compose](https://www.serverless.com/))

### 4. Firebase Kurulumu
1. [Firebase Console](https://console.firebase.google.com/)'a git
2. Yeni proje oluştur
3. Firestore Database aktive et (test modunda başlayabilirsin)
4. Proje Ayarları → Hizmet Hesapları → "Yeni Özel Anahtar Oluştur"
5. İndirilen JSON dosyasının içeriğini `.env` dosyasındaki `FIREBASE_SERVICE_ACCOUNT` değişkenine yaz (tek satır string olarak)

## 🚀 Çalıştırma

**Terminal 1 — WebSocket Sunucu:**
```bash
python server/websocket_server.py
```

**Terminal 2 — Simülatör:**
```bash
python simulator/simulator.py
```

**Dashboard:**
- `dashboard/index.html` dosyasını tarayıcıda aç
- (Tavsiye: VS Code Live Server eklentisi kullan)

## 📊 Dashboard Özellikleri
- 3 sensör için gerçek zamanlı kart görünümü
- Sıcaklık / Nem / Basınç sekmeli Chart.js grafikleri
- Aşım durumunda kart kırmızı ALERT animasyonu
- Canlı olay log paneli
- Bağlantı durumu göstergesi

## 📹 Video
> [Video linki buraya eklenecek]

## 📝 Rapor
> [Rapor linki buraya eklenecek]

---
*Proje Sahibi: [Adın Soyadın] — Bulut Bilişim Dersi, Proje 2*
