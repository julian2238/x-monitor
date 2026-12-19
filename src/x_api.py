"""Configuración compartida por el monitor y la descarga histórica."""

import os


def x_endpoint(path: str) -> tuple[str, dict[str, str]]:
    provider = os.getenv("X_PROVIDER", "twitterapi").strip().lower()
    if provider == "blipbird":
        base, variable = "https://api.blipbird.com", "BLIPBIRD_API_KEY"
    elif provider == "twitterapi":
        base, variable = "https://api.twitterapi.io", "TWITTER_API_KEY"
    else:
        raise ValueError("X_PROVIDER debe ser twitterapi o blipbird")

    key = os.getenv(variable, "").strip()
    if not key:
        raise ValueError(f"Falta configurar {variable}")
    return base + path, {"X-API-Key": key}
