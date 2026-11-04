import os
import json
import hashlib
import time
from pathlib import Path
from typing import List, Dict, Any, Optional
import httpx
from app.core.config import settings

class LLMClient:
    """
    Provider-agnostic LLM client with local disk-caching.
    Supports OpenAI, OpenRouter, Groq, Ollama, or any OpenAI-compatible API.
    Provides mock/offline responses when no API key is provided, enabling instant testing.
    """
    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        cache_dir: Optional[str] = None,
        temperature: Optional[float] = None,
    ):
        self.base_url = (base_url or settings.LLM_BASE_URL).rstrip("/")
        self.api_key = api_key if api_key is not None else settings.LLM_API_KEY
        self.model = model or settings.LLM_MODEL
        self.temperature = temperature if temperature is not None else settings.LLM_TEMPERATURE
        
        self.cache_dir = Path(cache_dir or settings.LLM_CACHE_DIR)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _get_cache_key(self, messages: List[Dict[str, str]], **kwargs) -> str:
        payload = {
            "base_url": self.base_url,
            "model": self.model,
            "temperature": self.temperature,
            "messages": messages,
            "extra": kwargs
        }
        encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def _read_cache(self, cache_key: str) -> Optional[Dict[str, Any]]:
        cache_file = self.cache_dir / f"{cache_key}.json"
        if cache_file.exists():
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return None
        return None

    def _write_cache(self, cache_key: str, data: Dict[str, Any]) -> None:
        cache_file = self.cache_dir / f"{cache_key}.json"
        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Warning: Failed to write to LLM cache: {e}")

    def chat(self, messages: List[Dict[str, str]], bypass_cache: bool = False, **kwargs) -> Dict[str, Any]:
        cache_key = self._get_cache_key(messages, **kwargs)
        
        if not bypass_cache:
            cached_data = self._read_cache(cache_key)
            if cached_data is not None:
                cached_data["cached"] = True
                return cached_data

        is_mock = not self.api_key or self.api_key.startswith("mock") or self.api_key == "demo"
        
        if is_mock:
            last_prompt = messages[-1]["content"] if messages else ""
            content = (
                f"[SIMULATED CLINICAL LLM RESPONSE for model={self.model}]\n"
                f"Processed query: {last_prompt[:120]}\n"
                f"Paracetamol standard adult dosage is 500mg-1000mg q4-6h (max 4000mg/day). "
                f"Pediatric dosage is strictly 10-15 mg/kg per dose."
            )
            response_payload = {
                "content": content,
                "model": self.model,
                "provider": "mock-offline",
                "timestamp": time.time(),
                "cached": False,
                "cache_key": cache_key,
            }
            self._write_cache(cache_key, response_payload)
            return response_payload

        endpoint = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        body = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            **kwargs
        }

        with httpx.Client(timeout=60.0) as client:
            resp = client.post(endpoint, headers=headers, json=body)
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]

        response_payload = {
            "content": content,
            "model": self.model,
            "provider": self.base_url,
            "timestamp": time.time(),
            "raw_response": data,
            "cached": False,
            "cache_key": cache_key,
        }
        self._write_cache(cache_key, response_payload)
        return response_payload

    def generate(self, prompt: str, system_prompt: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        return self.chat(messages, **kwargs)
