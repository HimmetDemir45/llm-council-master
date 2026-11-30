# LLM Council — Hibrit (Yerel + Bulut) Sürüm

![header](header.jpg)

> Bu proje **Andrej Karpathy'nin [llm-council](https://github.com/karpathy/llm-council)** projesi temel alınarak
> geliştirilmiştir. Üç aşamalı konsey fikri ve ilk backend/arayüz iskeleti orijinal projeye aittir.
> Bu sürümde eklenenler **"Orijinalden farklar"** başlığında listelenmiştir.

Birden fazla LLM'in (Groq Llama, Google Gemini, Ollama DeepSeek, vb.) bir kullanıcı sorusunu **3 aşamada** birlikte yanıtladığı bir konsey sistemi:

1. **Stage 1 — Bireysel Yanıtlar:** Her konsey modeli soruyu paralel olarak yanıtlar.
2. **Stage 2 — Eşler Arası Sıralama:** Modeller birbirinin yanıtlarını **anonim** olarak (Response A, B, C...) değerlendirir ve sıralar. Anonimleştirme önyargıyı önler.
3. **Stage 3 — Başkan Sentezi:** Başkan modeli (Chairman) tüm yanıtlardan ve sıralamalardan tek bir nihai cevap oluşturur.

**Stack:** FastAPI (Python 3.10+) + React 19 + Vite + JSON dosya tabanlı depolama. Server-Sent Events ile aşama-aşama streaming.

## Orijinalden farklar

| | Orijinal (karpathy/llm-council) | Bu sürüm |
|---|---|---|
| Sağlayıcılar | Sadece OpenRouter (ücretli öncü modeller) | **Ollama (yerel)**, **Groq**, **Google Gemini**, **OpenRouter** aynı konseyde |
| Maliyet | Her istek ücretli | Yerel model + ücretsiz katmanlarla **sıfır maliyetle** çalışabilir |
| Mimari | Tek dosyada OpenRouter istemcisi | `providers/` altında **registry + sağlayıcı adaptörleri**, `orchestrator.py` ile ayrılmış akış |
| Dağıtım | Backend + Vite dev sunucusu (iki port) | React build'i FastAPI'den **tek porttan** servis edilir |
| Arayüz | Temel sohbet | Karanlık mod, mobil uyum, markdown export, syntax highlighting, durdurma butonu, toast bildirimleri, konuşma arama/yeniden adlandırma |

---

## Özellikler

- 3 aşamalı konsey iş akışı (paralel sorgu + anonim eş değerlendirme + sentez)
- Aşama-aşama SSE streaming (her aşama tamamlandıkça anında görüntüleme)
- **Karanlık mod** (işletim sistemi temasını otomatik takip eder)
- **Mobil uyumlu** responsive arayüz
- Konuşma yönetimi: oluştur, sil, yeniden adlandır, ara
- **Markdown export** — konuşmayı `.md` olarak indir
- **Syntax highlighting** kod blokları için
- Çalışan istek için **durdurma butonu**
- Karakter sayacı + maksimum uzunluk kontrolü
- Toast bildirimleriyle kullanıcıya net hata mesajları
- Metadata (label_to_model, aggregate_rankings) kalıcı olarak saklanır — sayfa yenilemede kaybolmaz

---

## Gereksinimler

- **Python 3.10+** (uv veya pip ile)
- **Node.js 18+** ve npm
- En az bir LLM sağlayıcı API anahtarı (Groq veya Google önerilir, ücretsiz tier mevcut)
- Opsiyonel: yerel [Ollama](https://ollama.com/) kurulumu

---

## Kurulum

### 1. Repo'yu klonla

```bash
git clone https://github.com/HimmetDemir45/llm-council-master.git
cd llm-council-master
```

### 2. Ortam değişkenlerini ayarla

```bash
cp .env.example .env
```

Sonra `.env` dosyasını açıp en az **bir** API anahtarını doldur:

```
GOOGLE_API_KEY=AIza...
GROQ_API_KEY=gsk_...
# OPENROUTER_API_KEY=sk-or-...   # opsiyonel
# OLLAMA_BASE_URL=http://localhost:11434/v1  # yerel Ollama kullanıyorsan
```

Anahtar nereden alınır:
- **Google Gemini:** https://aistudio.google.com/app/apikey
- **Groq:** https://console.groq.com/keys
- **OpenRouter:** https://openrouter.ai/keys

### 3. Backend bağımlılıkları

`uv` (önerilen, hızlı):

```bash
uv sync
```

veya `pip`:

```bash
python -m venv .venv
.venv/Scripts/activate         # Windows
# source .venv/bin/activate    # Linux/macOS
pip install -e .
```

### 4. Frontend bağımlılıkları

```bash
cd frontend
npm install
cd ..
```

---

## Çalıştırma

### Geliştirme (iki ayrı terminal)

**Terminal 1 — Backend** (port 8001):

```bash
python -m backend.main
# veya: uv run python -m backend.main
```

**Terminal 2 — Frontend dev server** (port 5173):

```bash
cd frontend
npm run dev
```

Tarayıcıda http://localhost:5173 adresini aç. (`/api` istekleri Vite proxy'si ile 8001'e yönlendirilir.)

Ya da ikisini tek komutla başlat: `./start.sh`

### Üretim modu (tek port)

Frontend'i build et, backend her şeyi servis etsin:

```bash
cd frontend
npm run build
cd ..
python -m backend.main
```

Tarayıcıda http://localhost:8001 adresini aç.

---

## Konfigürasyon

### Konsey modellerini değiştirme

`backend/config.py` dosyasını düzenle:

```python
COUNCIL_MODELS = [
    "ollama/deepseek-r1:8b",
    "groq/llama-3.3-70b-versatile",
    "groq/llama-3.1-8b-instant",
    "google/gemini-2.5-flash",
]
CHAIRMAN_MODEL = "google/gemini-2.5-flash"
```

Model isimleri `<sağlayıcı>/<model-adı>` biçimindedir. Desteklenen sağlayıcılar: `ollama/`, `groq/`, `google/`, `openrouter/`.

### Ortam değişkenleri

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `GOOGLE_API_KEY` | — | Google Gemini için |
| `GROQ_API_KEY` | — | Groq için |
| `OPENROUTER_API_KEY` | — | OpenRouter için (opsiyonel) |
| `OLLAMA_BASE_URL` | `http://localhost:11434/v1` | Yerel Ollama URL'i |
| `HOST` | `0.0.0.0` | Backend bind adresi |
| `PORT` | `8001` | Backend portu |
| `LOG_LEVEL` | `INFO` | Log seviyesi |
| `CORS_ORIGINS` | `http://localhost:5173,http://localhost:3000` | Virgülle ayrılmış izinli kaynaklar |

---

## API Uç Noktaları

| Method | Path | Açıklama |
|---|---|---|
| `GET` | `/api/health` | Canlılık kontrolü |
| `GET` | `/api/conversations` | Konuşmaları listele |
| `POST` | `/api/conversations` | Yeni konuşma oluştur |
| `GET` | `/api/conversations/{id}` | Konuşmayı getir |
| `DELETE` | `/api/conversations/{id}` | Konuşmayı sil |
| `PATCH` | `/api/conversations/{id}/title` | Başlığı yeniden adlandır (body: `{"title": "..."}`) |
| `POST` | `/api/conversations/{id}/message` | Mesaj gönder, tüm aşamayı bekle |
| `POST` | `/api/conversations/{id}/message/stream` | Mesaj gönder, SSE ile aşama-aşama akıt |

İnteraktif API dokümantasyonu: http://localhost:8001/docs

---

## Klavye Kısayolları

- **Enter** — mesajı gönder
- **Shift+Enter** — yeni satır
- **Escape** (yeniden adlandırma sırasında) — iptal

---

## Veri Depolama

Konuşmalar `data/conversations/<uuid>.json` olarak saklanır. Veri tabanı yok — küçük ölçek için JSON yeterli.

Her assistant mesajı şunları içerir:
- `stage1`: her model için yanıt
- `stage2`: her model için ham değerlendirme + ayrıştırılmış sıralama
- `stage3`: başkanın sentezi
- `metadata`: `label_to_model` ve `aggregate_rankings` (sayfa yenilemede kaybolmaz)

---

## Sorun Giderme

**"Konsey üyelerinin hiçbiri yanıt veremedi"**
→ `.env` dosyasındaki API anahtarlarını kontrol et. Backend loglarında hangi sağlayıcının başarısız olduğunu göreceksin (`LOG_LEVEL=DEBUG` ile daha ayrıntılı log).

**Frontend "build klasörü bulunamadı" uyarısı**
→ Geliştirmedeysen sorun değil, `npm run dev`'i kullan. Üretimde `cd frontend && npm run build` çalıştır.

**Ollama modeli yanıt vermiyor**
→ Ollama'nın çalıştığından emin ol: `ollama list`. Modeli indir: `ollama pull deepseek-r1:8b`.

**CORS hatası**
→ `.env` içindeki `CORS_ORIGINS`'e frontend URL'ini ekle.

---

## Atıf

Orijinal proje: [karpathy/llm-council](https://github.com/karpathy/llm-council). Bu sürümdeki eklemeler Himmet Demir'e aittir.
