/**
 * app.js — Dashboard Uygulama Mantığı
 * =====================================
 * WebSocket sunucusuna bağlanır, gelen sensör verilerini
 * ekrana yansıtır ve Chart.js ile canlı grafik çizer.
 */

// ── Sabitler ──────────────────────────────────────────────────────────────────
const WS_URL       = "ws://localhost:8765";
const MAX_POINTS   = 30;    // Grafikte tutulacak max nokta sayısı
const TEMP_THRESH  = 75;    // °C — alert eşiği
const HUM_THRESH   = 85;    // % — alert eşiği
const MAX_LOG      = 80;    // Log listesinde tutulacak max satır

// ── Durum Değişkenleri ────────────────────────────────────────────────────────
let ws;
let totalMessages = 0;
let totalAlerts   = 0;
let activeSensors = new Set();
let currentMetric = "temperature";
let reconnectTimer;

// Sensör başına veri geçmişi
const history = {
  "sensor-01": { temperature: [], humidity: [], pressure: [], labels: [] },
  "sensor-02": { temperature: [], humidity: [], pressure: [], labels: [] },
  "sensor-03": { temperature: [], humidity: [], pressure: [], labels: [] },
};

// Tüm sıcaklıkların ortalaması için
const lastTemp = { "sensor-01": null, "sensor-02": null, "sensor-03": null };

// ── Chart.js Başlatma ─────────────────────────────────────────────────────────
const COLORS = {
  "sensor-01": { line: "#3b82f6", bg: "rgba(59,130,246,.12)" },
  "sensor-02": { line: "#10b981", bg: "rgba(16,185,129,.12)" },
  "sensor-03": { line: "#f59e0b", bg: "rgba(245,158,11,.12)" },
};

const chart = new Chart(document.getElementById("main-chart"), {
  type: "line",
  data: {
    labels: [],
    datasets: Object.keys(history).map(sensorId => ({
      label: sensorId,
      data: [],
      borderColor: COLORS[sensorId].line,
      backgroundColor: COLORS[sensorId].bg,
      borderWidth: 2,
      pointRadius: 3,
      pointHoverRadius: 6,
      tension: 0.4,
      fill: true,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    interaction: { mode: "index", intersect: false },
    plugins: {
      legend: {
        labels: { color: "#94a3b8", font: { family: "JetBrains Mono", size: 11 } },
      },
      tooltip: {
        backgroundColor: "#1c2333",
        borderColor: "#1f2d45",
        borderWidth: 1,
        titleColor: "#e2e8f0",
        bodyColor:  "#94a3b8",
      },
    },
    scales: {
      x: {
        ticks: { color: "#64748b", font: { family: "JetBrains Mono", size: 10 }, maxTicksLimit: 8 },
        grid:  { color: "rgba(31,45,69,.6)" },
      },
      y: {
        ticks: { color: "#64748b", font: { family: "JetBrains Mono", size: 10 } },
        grid:  { color: "rgba(31,45,69,.6)" },
      },
    },
    animation: { duration: 200 },
  },
});

// ── WebSocket Bağlantısı ──────────────────────────────────────────────────────
function connect() {
  clearTimeout(reconnectTimer);

  setBadge(false, "Bağlanıyor...");

  ws = new WebSocket(WS_URL);

  ws.onopen = () => {
    setBadge(true, "Bağlandı");

    // Sunucuya rolümüzü bildir (consumer = dashboard)
    ws.send(JSON.stringify({ role: "consumer" }));
    addLog("system", "WebSocket bağlantısı kuruldu.");
  };

  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      handleData(data);
    } catch (e) {
      console.warn("JSON parse hatası:", e);
    }
  };

  ws.onclose = () => {
    setBadge(false, "Bağlantı kesildi");
    addLog("system", "Bağlantı kesildi. 3 sn sonra yeniden denenecek...");
    reconnectTimer = setTimeout(connect, 3000);
  };

  ws.onerror = () => {
    setBadge(false, "Hata");
  };
}

// ── Gelen Veriyi İşle ────────────────────────────────────────────────────────
function handleData(data) {
  const { deviceId, timestamp, temperature, humidity, pressure } = data;

  if (!history[deviceId]) return;

  // İstatistikler
  totalMessages++;
  activeSensors.add(deviceId);
  lastTemp[deviceId] = temperature;

  const isAlert = temperature > TEMP_THRESH || humidity > HUM_THRESH;
  if (isAlert) totalAlerts++;

  // Sensör kartını güncelle
  updateSensorCard(deviceId, temperature, humidity, pressure, timestamp, isAlert);

  // Grafik verisini güncelle
  updateChartData(deviceId, temperature, humidity, pressure, timestamp);

  // İstatistik kartlarını güncelle
  updateStats();

  // Log'a ekle
  const alertMsg = isAlert
    ? `🚨 ALERT — Temp:${temperature}°C Nem:${humidity}%`
    : `✅ Temp:${temperature}°C  Nem:${humidity}%  Basınç:${pressure}hPa`;
  addLog(deviceId, alertMsg, isAlert ? "alert" : "ok");
}

// ── Sensör Kartı Güncelle ─────────────────────────────────────────────────────
function updateSensorCard(id, temp, hum, pres, ts, isAlert) {
  const safe = id.replace(/[^a-z0-9-]/g, "");

  setText(`temp-${safe}`,   `${temp}°`);
  setText(`hum-${safe}`,    `${hum}%`);
  setText(`pres-${safe}`,   pressure3(pres));
  setText(`ts-${safe}`,     formatTs(ts));

  // Değerlere göre renk
  setClass(`temp-${safe}`, temp > TEMP_THRESH ? "metric-val high" : "metric-val ok");
  setClass(`hum-${safe}`,  hum  > HUM_THRESH  ? "metric-val high" : "metric-val ok");
  setClass(`pres-${safe}`, "metric-val");

  // Kart durum badge
  const statusEl = document.getElementById(`status-${safe}`);
  if (statusEl) {
    statusEl.textContent   = isAlert ? "ALERT" : "OK";
    statusEl.className     = `sensor-status ${isAlert ? "status-alert" : "status-ok"}`;
  }

  // Kart glow
  const card = document.getElementById(`card-${safe}`);
  if (card) {
    card.classList.toggle("alert-active", isAlert);
  }
}

// ── Grafik Verisini Güncelle ──────────────────────────────────────────────────
function updateChartData(sensorId, temp, hum, pres, ts) {
  const h   = history[sensorId];
  const lbl = formatTs(ts);

  h.labels.push(lbl);
  h.temperature.push(temp);
  h.humidity.push(hum);
  h.pressure.push(pres);

  // MAX_POINTS aşılınca en eskiyi sil
  if (h.labels.length > MAX_POINTS) {
    h.labels.shift();
    h.temperature.shift();
    h.humidity.shift();
    h.pressure.shift();
  }

  refreshChart();
}

function refreshChart() {
  const sensors = Object.keys(history);

  // Ortak label için en uzun sensörün labellarını kullan
  const longestSensor = sensors.reduce((a, b) =>
    history[a].labels.length >= history[b].labels.length ? a : b
  );
  chart.data.labels = history[longestSensor].labels;

  sensors.forEach((sensorId, i) => {
    chart.data.datasets[i].data = history[sensorId][currentMetric];
  });

  chart.update("none"); // animasyonsuz hızlı güncelleme
}

// ── Metrik Sekme Değiştir ─────────────────────────────────────────────────────
function switchMetric(metric) {
  currentMetric = metric;

  document.querySelectorAll(".tab-btn").forEach(btn => btn.classList.remove("active"));
  document.getElementById(`tab-${metric === "temperature" ? "temp" : metric === "humidity" ? "hum" : "pres"}`)
           .classList.add("active");

  refreshChart();
}

// ── İstatistik Kartları ───────────────────────────────────────────────────────
function updateStats() {
  setText("stat-total",   totalMessages);
  setText("stat-sensors", activeSensors.size);
  setText("stat-alerts",  totalAlerts);

  const temps = Object.values(lastTemp).filter(v => v !== null);
  const avg   = temps.length ? (temps.reduce((a, b) => a + b, 0) / temps.length).toFixed(1) : "—";
  setText("stat-avgtemp", avg !== "—" ? `${avg}°` : "—");
}

// ── Canlı Log ─────────────────────────────────────────────────────────────────
function addLog(device, msg, type = "") {
  const list    = document.getElementById("log-list");
  const entry   = document.createElement("div");
  entry.className = `log-entry ${type}`;
  entry.innerHTML = `
    <span class="log-time">${new Date().toLocaleTimeString("tr-TR")}</span>
    <span class="log-device">[${device}]</span>
    <span class="log-msg">${msg}</span>
  `;
  list.prepend(entry);

  // Eski satırları temizle
  while (list.children.length > MAX_LOG) {
    list.removeChild(list.lastChild);
  }
}

// ── Bağlantı Badge ────────────────────────────────────────────────────────────
function setBadge(connected, text) {
  const badge = document.getElementById("conn-badge");
  const span  = document.getElementById("conn-text");
  badge.classList.toggle("connected", connected);
  span.textContent = text;
}

// ── Yardımcı Fonksiyonlar ─────────────────────────────────────────────────────
function setText(id, val) {
  const el = document.getElementById(id);
  if (el) el.textContent = val;
}

function setClass(id, cls) {
  const el = document.getElementById(id);
  if (el) el.className = cls;
}

function formatTs(tsMs) {
  return new Date(tsMs).toLocaleTimeString("tr-TR");
}

function pressure3(val) {
  return val ? val.toFixed(0) : "—";
}

// ── Başlat ────────────────────────────────────────────────────────────────────
connect();
