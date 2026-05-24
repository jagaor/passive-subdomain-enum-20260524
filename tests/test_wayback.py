"""
Tests del módulo Wayback Machine CDX.
Autor: Javier Garrido Ortiz

Usa respuestas mockeadas para no depender de conectividad externa.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from sources.wayback import _extraer_subdominio, obtener_subdominios_wayback


class TestExtraerSubdominio:
    """Tests unitarios de la función de extracción de subdominios desde URLs."""

    def test_url_valida(self):
        resultado = _extraer_subdominio("https://api.example.com/path", "example.com")
        assert resultado == "api.example.com"

    def test_url_con_puerto(self):
        resultado = _extraer_subdominio("http://dev.example.com:8080/page", "example.com")
        assert resultado == "dev.example.com"

    def test_dominio_diferente(self):
        resultado = _extraer_subdominio("https://api.otro.com/path", "example.com")
        assert resultado is None

    def test_url_malformada(self):
        resultado = _extraer_subdominio("", "example.com")
        assert resultado is None

    def test_dominio_raiz_incluido(self):
        resultado = _extraer_subdominio("https://example.com/", "example.com")
        assert resultado == "example.com"


class TestObtenerSubdominiosWayback:
    """Tests de integración con respuestas mockeadas."""

    @pytest.mark.asyncio
    async def test_parsea_respuesta_cdx(self):
        """Verifica extracción desde respuesta CDX típica."""
        # La API CDX devuelve la cabecera en la primera fila
        respuesta_mock = [
            ["original"],
            ["https://api.example.com/v1/users"],
            ["https://auth.example.com/login"],
            ["https://cdn.example.com/static/app.js"],
            ["https://malicious.otro.com/x"],  # debe descartarse
        ]

        mock_response = MagicMock()
        mock_response.json.return_value = respuesta_mock
        mock_response.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(return_value=mock_response)

        with patch("sources.wayback.httpx.AsyncClient", return_value=mock_client):
            resultado = await obtener_subdominios_wayback("example.com", timeout=5)

        assert "api.example.com" in resultado
        assert "auth.example.com" in resultado
        assert "cdn.example.com" in resultado
        assert "malicious.otro.com" not in resultado

    @pytest.mark.asyncio
    async def test_salta_cabecera(self):
        """Verifica que la fila de cabecera [original] no se procesa como URL."""
        respuesta_mock = [["original"]]  # Solo cabecera, sin datos

        mock_response = MagicMock()
        mock_response.json.return_value = respuesta_mock
        mock_response.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(return_value=mock_response)

        with patch("sources.wayback.httpx.AsyncClient", return_value=mock_client):
            resultado = await obtener_subdominios_wayback("example.com", timeout=5)

        assert resultado == set()
