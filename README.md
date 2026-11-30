# LLM Council — Hibrit (Yerel + Bulut) Sürüm

![header](header.jpg)

> Bu proje, **Andrej Karpathy'nin [llm-council](https://github.com/karpathy/llm-council)** projesi temel alınarak
> geliştirilmiştir. Üç aşamalı konsey fikri, arayüz ve backend iskeleti orijinal projeye aittir.
> Bu repodaki eklemeler aşağıda **"Bu sürümde neler farklı?"** başlığında listelenmiştir.

Bir soruyu tek bir modele sormak yerine bir **model konseyine** sorar:

1. **Aşama 1 — Bağımsız cevaplar:** Her konsey üyesi soruyu paralel olarak cevaplar.
2. **Aşama 2 — Anonim hakemlik:** Her model, kimin yazdığını bilmeden diğer cevapları değerlendirip sıralar.
3. **Aşama 3 — Sentez:** Başkan model, cevapları ve sıralamaları tek bir nihai cevapta birleştirir.

## Bu sürümde neler farklı?

| | Orijinal | Bu sürüm |
|---|---|---|
| Sağlayıcı | Sadece OpenRouter (ücretli öncü modeller) | **Ollama (yerel)**, **Groq**, **Google Gemini** ve **OpenRouter** aynı konseyde |
| Maliyet | Her istek ücretli | Yerel + ücretsiz katmanlarla **sıfır maliyetle** çalışabilir |
| Model seçimi | Sabit OpenRouter ID'leri | Önekle yönlendirme: `ollama/…`, `groq/…`, `google/…`, `openrouter/…` |
| Dağıtım | Backend (8001) + Vite dev sunucusu (5173) | React build'i FastAPI'den **tek porttan** servis edilir, `ngrok` ile dışarı açılabilir |

Sağlayıcıya göre yönlendirme `backend/openrouter.py` içindeki `query_model` fonksiyonunda yapılır.
Bir model hata verirse konsey çökmez, o üye o tur atlanır.

## Kurulum

```bash
# Backend bağımlılıkları (uv)
uv sync

# Frontend
cd frontend && npm install && cd ..

# Anahtarlar
cp .env.example .env   # kullandığın sağlayıcıların anahtarlarını doldur
```

Yerel model için [Ollama](https://ollama.com) kurulu olmalı: `ollama pull deepseek-r1:8b`

Konsey üyeleri ve başkan model `backend/config.py` içinden değiştirilir.

## Çalıştırma

**Geliştirme** (hot reload, iki port):

```bash
./start.sh        # backend: http://localhost:8001, frontend: http://localhost:5173
```

**Tek port** (build alıp FastAPI üzerinden):

```bash
cd frontend && npm run build && cd ..
uv run python -m backend.main      # http://localhost:8001
ngrok http 8001                    # (isteğe bağlı) dışarıya açmak için
```

## Teknolojiler

FastAPI · httpx (async) · React + Vite · uv · Ollama · Groq · Gemini API · OpenRouter
