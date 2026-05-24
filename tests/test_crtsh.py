"""
Tests del módulo crt.sh.
Autor: Javier Garrido Ortiz

Usa respuestas mockeadas para no depender de conectividad externa.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

# Aseguramos que se puede importar desde src/
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from sources.crtsh import _normalizar_nombre, obtener_subdominios_crtsh


class TestNormalizarNombre:
    """Tests unitarios de la función de normalización de nombres."""

    def test_subdominio_valido(self):
        resultado = _normalizar_nombre("api.example.com", "example.com")
        assert resultado == "api.example.com"

    def test_wildcard_se_elimina(self):
        resultado = _normalizar_nombre("*.example.com", "example.com")
        assert resultado == "example.com"

    def test_dominio_diferente_descartado(self):
        resultado = _normalizar_nombre("api.otro.com", "example.com")
        assert resultado is None

    def test_cadena_vacia_descartada(self):
        resultado = _normalizar_nombre("", "example.com")
        assert resultado is None

    def test_ip_descartada(self):
        # Una IP no debe pasar la validación de dominio
        resultado = _normalizar_nombre("192.168.1.1", "example.com")
        assert resultado is None

    def test_normaliza_a_minusculas(self):
        resultado = _normalizar_nombre("API.EXAMPLE.COM", "example.com")
        assert resultado == "api.example.com"


class TestObtenerSubdominiosCrtsh:
    """Tests de integración con respuestas mockeadas."""

    @pytest.mark.asyncio
    async def test_parsea_respuesta_correctamente(self):
        """Verifica que se extraen subdominios de una respuesta JSON válida."""
        respuesta_mock = [
            {"name_value": "api.example.com\nauth.example.com", "common_name": "www.example.com"},
            {"name_value": "cdn.example.com", "common_name": "example.com"},
            {"name_value": "evil.otro.com", "common_name": "otro.com"},  # debe ser descartado
        ]

        mock_response = MagicMock()
        mock_response.json.return_value = respuesta_mock
        mock_response.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(return_value=mock_response)

        with patch("sources.crtsh.httpx.AsyncClient", return_value=mock_client):
            resultado = await obtener_subdominios_crtsh("example.com", timeout=5)

        assert "api.example.com" in resultado
        assert "auth.example.com" in resultado
        assert "www.example.com" in resultado
        assert "cdn.example.com" in resultado
        assert "evil.otro.com" not in resultado

    @pytest.mark.asyncio
    async def test_maneja_respuesta_vacia(self):
        """Verifica comportamiento con respuesta JSON vacía."""
        mock_response = MagicMock()
        mock_response.json.return_value = []
        mock_response.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.get = AsyncMock(return_value=mock_response)

        with patch("sources.crtsh.httpx.AsyncClient", return_value=mock_client):
            resultado = await obtener_subdominios_crtsh("example.com", timeout=5)

        assert resultado == set()
