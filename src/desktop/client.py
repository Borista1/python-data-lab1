import os
from urllib.parse import quote
import httpx


class ApiError(Exception):
    pass


class ApiClient:
    def __init__(self, base_url=None):
        self.base = (base_url or os.getenv("API_URL", "http://127.0.0.1:8000")).rstrip(
            "/"
        )

    def request(self, method, path, **kwargs):
        try:
            response = httpx.request(method, self.base + path, timeout=8, **kwargs)
            data = response.json()
        except (httpx.RequestError, httpx.InvalidURL, ValueError) as exc:
            raise ApiError(
                f"Нет ответа API по адресу {self.base}. Проверьте адрес и запустите сервер по README. {exc}"
            ) from exc
        if response.is_error:
            detail = data.get("detail", response.reason_phrase)
            if isinstance(detail, list):
                detail = ", ".join(str(e["loc"][-1]) for e in detail)
            raise ApiError(f"HTTP {response.status_code} — {detail}")
        return data

    def health(self):
        return self.request("GET", "/health")

    def group_stats(self, name):
        return self.request("GET", "/groups/" + quote(name, safe="") + "/stats")

    def top_features(self):
        return self.request("GET", "/features/top", params={"limit": 5})

    def predict(self, fields):
        return self.request("POST", "/predict", json=fields)
