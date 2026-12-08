from __future__ import annotations

import os
import time
from typing import Any
import requests

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


def api_request(
    method: str,
    endpoint: str,
    params: dict | list[tuple[str, Any]] | None = None,
    json_data: dict | None = None,
    files: dict | None = None,
) -> tuple[bool, Any, float]:
    url = f"{API_BASE_URL}{endpoint}"
    start_time = time.perf_counter()

    try:
        response = requests.request(
            method=method,
            url=url,
            params=params,
            json=json_data,
            files=files,
            timeout=60,
        )
        elapsed = time.perf_counter() - start_time
    except requests.exceptions.ConnectionError:
        return (
            False,
            f"שגיאת תקשורת: לא ניתן להתחבר לשרת ה-Backend בכתובת {API_BASE_URL}. ודא שהשרת פועל.",
            0.0,
        )
    except Exception as exc:
        return False, f"שגיאה בלתי צפויה בפנייה לשרת: {exc}", 0.0

    if response.status_code in (200, 201):
        try:
            return True, response.json(), elapsed
        except ValueError:
            return True, {}, elapsed

    error_detail = "שגיאה לא ידועה מהשרת"
    try:
        body = response.json()
        detail = body.get("detail", body)
        if isinstance(detail, str):
            error_detail = detail
        elif isinstance(detail, list):
            msgs = []
            for err in detail:
                loc = " -> ".join(str(x) for x in err.get("loc", []))
                msg = err.get("msg", "")
                msgs.append(f"[{loc}]: {msg}")
            error_detail = " | ".join(msgs)
    except ValueError:
        error_detail = response.text or f"HTTP Error {response.status_code}"

    status_map = {
        400: "בקשה שגויה (400 Bad Request)",
        404: "לא נמצא (404 Not Found)",
        422: "שגיאת וולידציה בנתונים (422 Unprocessable Entity)",
        500: "שגיאת שרת פנימית (500 Internal Server Error)",
    }
    prefix = status_map.get(response.status_code, f"שגיאה ({response.status_code})")
    return False, f"{prefix}: {error_detail}", elapsed


class APIClient:
    @staticmethod
    def get_documents(
        document_id: int | None = None,
        name: str | None = None,
        author: str | None = None,
        publication_year: int | None = None,
        source: str | None = None,
        words: list[str] | None = None,
    ) -> tuple[bool, Any, float]:
        params: dict[str, Any] = {}
        if document_id is not None:
            params["document_id"] = document_id
        if name:
            params["name"] = name
        if author:
            params["author"] = author
        if publication_year is not None:
            params["publication_year"] = publication_year
        if source:
            params["source"] = source
        if words is not None:
            params["words"] = [word for word in words if word.strip()]
        return api_request("GET", "/documents", params=params)

    @staticmethod
    def upload_document(file_name: str, file_bytes: bytes) -> tuple[bool, Any, float]:
        files = {"file": (file_name, file_bytes, "text/plain")}
        return api_request("POST", "/documents/upload", files=files)

    @staticmethod
    def get_words(document_ids: list[int] | None = None) -> tuple[bool, Any, float]:
        params = {"document_ids": document_ids} if document_ids is not None else None
        return api_request("GET", "/words", params=params)

    @staticmethod
    def get_word_occurrences(words: list[str]) -> tuple[bool, Any, float]:
        params = [("words", w) for w in words if w.strip()]
        return api_request("GET", "/words/occurrences", params=params)

    @staticmethod
    def get_word_by_location(
        location_type: str,
        document_id: int | None = None,
        line_number: int | None = None,
        position_in_line: int | None = None,
        recipe_id: int | None = None,
        sentence_number: int | None = None,
        position_in_sentence: int | None = None,
    ) -> tuple[bool, Any, float]:
        params: dict[str, Any] = {"location_type": location_type}
        if location_type == "physical":
            params["document_id"] = document_id
            params["line_number"] = line_number
            params["position_in_line"] = position_in_line
        else:
            params["recipe_id"] = recipe_id
            params["sentence_number"] = sentence_number
            params["position_in_sentence"] = position_in_sentence
        return api_request("GET", "/words/by-location", params=params)

    @staticmethod
    def get_word_context(occurrence_id: int, lines: int = 2) -> tuple[bool, Any, float]:
        return api_request(
            "GET",
            f"/words/occurrences/{occurrence_id}/context",
            params={"lines": lines},
        )

    @staticmethod
    def get_words_index(word_ids: list[int] | None = None) -> tuple[bool, Any, float]:
        params = [("word_ids", wid) for wid in word_ids] if word_ids else None
        return api_request("GET", "/words/index", params=params)

    @staticmethod
    def get_groups() -> tuple[bool, Any, float]:
        return api_request("GET", "/groups")

    @staticmethod
    def create_group(name: str) -> tuple[bool, Any, float]:
        return api_request("POST", "/groups", json_data={"name": name})

    @staticmethod
    def add_words_to_group(group_id: int, words: list[str]) -> tuple[bool, Any, float]:
        return api_request("POST", f"/groups/{group_id}/words", json_data={"words": words})

    @staticmethod
    def get_group_occurrences(group_id: int) -> tuple[bool, Any, float]:
        return api_request("GET", f"/groups/{group_id}/occurrences")

    @staticmethod
    def get_group_index(group_id: int) -> tuple[bool, Any, float]:
        return api_request("GET", f"/groups/{group_id}/index")

    @staticmethod
    def get_expressions() -> tuple[bool, Any, float]:
        return api_request("GET", "/expressions")

    @staticmethod
    def create_expression(name: str) -> tuple[bool, Any, float]:
        return api_request("POST", "/expressions", json_data={"name": name})

    @staticmethod
    def search_expression_occurrences(words: list[str]) -> tuple[bool, Any, float]:
        params = [("words", w) for w in words if w.strip()]
        return api_request("GET", "/expressions/search", params=params)

    @staticmethod
    def get_expression_occurrences(expression_id: int) -> tuple[bool, Any, float]:
        return api_request("GET", f"/expressions/{expression_id}/occurrences")

    @staticmethod
    def get_document_statistics(document_id: int) -> tuple[bool, Any, float]:
        return api_request("GET", f"/statistics/documents/{document_id}")

    @staticmethod
    def get_word_frequencies(document_id: int | None = None) -> tuple[bool, Any, float]:
        params = {"document_id": document_id} if document_id is not None else None
        return api_request("GET", "/statistics/word-frequencies", params=params)

    @staticmethod
    def get_apriori(
        min_support: float = 0.1,
        min_confidence: float = 0.5,
        max_size: int = 3,
        document_id: int | None = None,
    ) -> tuple[bool, Any, float]:
        params: dict[str, Any] = {
            "min_support": min_support,
            "min_confidence": min_confidence,
            "max_size": max_size,
        }
        if document_id is not None:
            params["document_id"] = document_id
        return api_request("GET", "/data-mining/apriori", params=params)
