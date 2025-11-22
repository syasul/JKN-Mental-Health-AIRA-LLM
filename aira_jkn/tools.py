import requests
import json
import time
from typing import Optional

def call_ollama(
    prompt: str,
    model: str = "gpt-oss:120b-cloud",   # atau "phi3", "llama3", dll
    url: str = "http://localhost:11436/api/generate",
    timeout: int = 120
) -> str:
    """
    Wrapper aman untuk Ollama API.
    Returns: teks respons, atau pesan fallback jika gagal.
    """
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,   # ← penting! agar tidak perlu parse line-by-line
    }

    try:
        # Kirim request
        r = requests.post(url, json=payload, timeout=timeout)
        r.raise_for_status()  # raise HTTPError jika 4xx/5xx

        data = r.json()

        # Ambil response (format Ollama v0.1.43+)
        if "response" in data:
            return data["response"].strip()
        elif "error" in data:
            raise ValueError(f"Ollama error: {data['error']}")
        else:
            raise ValueError("Unexpected Ollama response format")

    except requests.exceptions.ConnectionError:
        return "❌ Gagal koneksi ke Ollama. Pastikan 'ollama serve' sedang berjalan."
    except requests.exceptions.Timeout:
        return "⏳ Respon terlalu lama. Silakan coba lagi nanti."
    except ValueError as e:
        return f"⚠️ Model error: {str(e)}"
    except Exception as e:
        return f"🔧 Error teknis: {type(e).__name__}"

# Helper untuk debug
if __name__ == "__main__":
    print("🔧 Testing Ollama Cloud...")
    print("Model:", "gpt-oss:120b-cloud")
    res = call_ollama("Halo, siapa kamu? Jawab dalam 5 kata.", model="gpt-oss:120b-cloud")
    print("✅ Response:", repr(res))