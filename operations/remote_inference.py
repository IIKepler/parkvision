"""Client used only in the live inference subprocess."""

import http.client
import json
from urllib.parse import urlsplit

from inference_service.protocol import MAX_RESULT, parse_result


def validate_remote(url, token):
    endpoint = urlsplit(url)
    if (
        not endpoint.hostname
        or endpoint.scheme not in ("http", "https")
        or endpoint.username is not None
        or endpoint.password is not None
        or endpoint.query
        or endpoint.fragment
        or endpoint.path not in ("", "/")
        or endpoint.port == 0
    ):
        raise ValueError("PARKVISION_ONNX_URL debe ser el origen HTTP(S) del servicio.")
    if endpoint.scheme == "http" and endpoint.hostname not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("Usa HTTPS para el servicio remoto o HTTP en un túnel local.")
    if not token or not token.isascii() or not token.isprintable() or token != token.strip():
        raise ValueError("Configura PARKVISION_ONNX_TOKEN con un secreto ASCII.")


class RemoteDetector:
    def __init__(self, url, token, size):
        validate_remote(url, token)
        endpoint = urlsplit(url)
        connection = http.client.HTTPSConnection if endpoint.scheme == "https" else http.client.HTTPConnection
        self.connection = connection(endpoint.hostname, endpoint.port, timeout=3)
        self.headers = {
            "Authorization": "Bearer " + token,
            "Content-Type": "image/jpeg",
            "X-Image-Size": str(size),
        }

    def detect(self, sequence, jpeg):
        try:
            self.connection.request(
                "POST", "/detect", body=jpeg, headers={**self.headers, "X-Frame-Id": str(sequence)}
            )
            response = self.connection.getresponse()
            if response.status != 200:
                raise ValueError("Servicio de inferencia no disponible.")
            body = response.read(MAX_RESULT + 1)
            if len(body) > MAX_RESULT:
                raise ValueError("Respuesta demasiado grande.")
            return parse_result(json.loads(body), sequence)
        except (OSError, http.client.HTTPException, ValueError, RecursionError):
            self.connection.close()
            raise
