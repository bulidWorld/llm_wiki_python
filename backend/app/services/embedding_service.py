from hashlib import sha256
import json
import math
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.core.config import get_settings
from app.core.errors import AppError


class EmbeddingService:
    def __init__(self, dimensions: int | None = None) -> None:
        settings = get_settings()
        self.settings = settings
        self.dimensions = dimensions or settings.embedding_dimensions

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if self.settings.embedding_api_base_url:
            return self._embed_texts_remote(texts)
        return [self.embed_text(text) for text in texts]

    def embed_text(self, text: str) -> list[float]:
        if self.settings.embedding_api_base_url:
            return self._embed_texts_remote([text])[0]
        # Deterministic local embeddings keep development, tests, and offline installs usable.
        vector = [0.0] * self.dimensions
        tokens = tokenize(text)
        if not tokens:
            return vector

        for token in tokens:
            digest = sha256(token.encode("utf-8")).digest()
            bucket = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[bucket] += sign

        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            return vector
        return [value / norm for value in vector]

    def _embed_texts_remote(self, texts: list[str]) -> list[list[float]]:
        endpoint = self.settings.embedding_api_base_url
        if endpoint is None:
            return []

        url = endpoint.rstrip("/")
        if not url.endswith("/embeddings"):
            url = f"{url}/embeddings"

        body = json.dumps({"model": self.settings.embedding_model, "input": texts}).encode("utf-8")
        headers = {"content-type": "application/json"}
        if self.settings.embedding_api_key:
            headers["authorization"] = f"Bearer {self.settings.embedding_api_key}"

        request = Request(url, data=body, headers=headers, method="POST")
        try:
            with urlopen(request, timeout=30) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise AppError(
                code="EMBEDDING_PROVIDER_ERROR",
                message="Embedding 服务返回错误",
                detail={"status_code": exc.code},
            ) from exc
        except (URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise AppError(
                code="EMBEDDING_PROVIDER_ERROR",
                message="Embedding 服务调用失败",
                detail={"error": str(exc)},
            ) from exc

        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(data, list) or len(data) != len(texts):
            raise AppError(
                code="EMBEDDING_PROVIDER_INVALID_RESPONSE",
                message="Embedding 服务响应格式不正确",
            )

        vectors: list[list[float]] = []
        for item in sorted(data, key=lambda value: value.get("index", 0)):
            vector = item.get("embedding") if isinstance(item, dict) else None
            if not isinstance(vector, list) or not all(isinstance(value, int | float) for value in vector):
                raise AppError(
                    code="EMBEDDING_PROVIDER_INVALID_RESPONSE",
                    message="Embedding 向量格式不正确",
                )
            vectors.append([float(value) for value in vector])
        return vectors


def tokenize(text: str) -> list[str]:
    normalized = text.lower()
    tokens: list[str] = []
    current = []

    for char in normalized:
        if char.isalnum() or "\u4e00" <= char <= "\u9fff":
            current.append(char)
        else:
            if current:
                tokens.extend(split_token("".join(current)))
                current = []

    if current:
        tokens.extend(split_token("".join(current)))
    return tokens


def split_token(value: str) -> list[str]:
    if not value:
        return []
    if any("\u4e00" <= char <= "\u9fff" for char in value):
        return [value[index : index + 2] for index in range(max(len(value) - 1, 1))]
    return [value]
