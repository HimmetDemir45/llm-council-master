"""Configuration for the LLM Council."""

import os
from dotenv import load_dotenv

# .env dosyasındaki anahtarları yükle
load_dotenv()

# API Anahtarları
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# Ollama Yerel Ayarları
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")

# Konsey üyeleri (hibrit yapı). Önek, isteğin hangi sağlayıcıya gideceğini belirler:
#   ollama/<model>      -> yerel Ollama sunucusu
#   groq/<model>        -> Groq API
#   google/<model>      -> Google Gemini API
#   openrouter/<model>  -> OpenRouter (ör. "openrouter/mistralai/mistral-7b-instruct:free")
COUNCIL_MODELS = [
    "ollama/deepseek-r1:8b",
    "groq/llama-3.3-70b-versatile",
    "groq/llama-3.1-8b-instant",
    "google/gemini-2.5-flash",
]

# Başkan modeli: konseyin cevaplarını ve sıralamalarını tek bir nihai cevapta birleştirir
CHAIRMAN_MODEL = "google/gemini-2.5-flash"

# Veri depolama dizini
DATA_DIR = "data/conversations"
