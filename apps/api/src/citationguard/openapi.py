"""Export the OpenAPI document. ``citationguard openapi > docs/api/openapi.yaml``."""

from __future__ import annotations

from typing import Any

from citationguard.core.config import Settings


def spec() -> dict[str, Any]:
    from citationguard.main import create_app

    app = create_app(Settings())
    document: dict[str, Any] = app.openapi()
    document["servers"] = [{"url": "http://localhost:5930", "description": "Local (make up)"}]
    return document


def to_yaml(document: dict[str, Any]) -> str:
    import yaml

    dumped: str = yaml.safe_dump(document, sort_keys=False, allow_unicode=True, width=100)
    return dumped
