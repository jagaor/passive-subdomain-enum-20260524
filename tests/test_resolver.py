"""
Tests del módulo de resolución DNS.
Autor: Javier Garrido Ortiz

Mockea socket.getaddrinfo para no realizar resoluciones reales.
"""

import asyncio
import pytest
from unittest.mock import patch

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from resolver import resolver_subdominios


class TestResolverSubdominios:
    """Tests del resolver DNS asíncrono."""

    @pytest.mark.asyncio
    async def test_resuelve_correctamente(self):
        """Verifica que se devuelve la IP cuando la resolución tiene éxito."""
        # Simulamos respuesta positiva de getaddrinfo
        respuesta_mock = [(None, None, None, None, ("93.184.216.34", 0))]

        with patch("resolver.socket.getaddrinfo", return_value=respuesta_mock):
            resultado = await resolver_subdominios(["example.com"])

        assert resultado["example.com"] == "93.184.216.34"

    @pytest.mark.asyncio
    async def test_maneja_fallo_dns(self):
        """Verifica que un fallo DNS devuelve cadena vacía, sin lanzar excepción."""
        import socket

        with patch("resolver.socket.getaddrinfo", side_effect=socket.gaierror):
            resultado = await resolver_subdominios(["noexiste.example.com"])

        assert resultado["noexiste.example.com"] == ""

    @pytest.mark.asyncio
    async def test_multiples_subdominios(self):
        """Verifica procesamiento en lote."""
        respuesta_mock = [(None, None, None, None, ("1.2.3.4", 0))]

        with patch("resolver.socket.getaddrinfo", return_value=respuesta_mock):
            resultado = await resolver_subdominios(["a.example.com", "b.example.com"])

        assert len(resultado) == 2
        assert all(v == "1.2.3.4" for v in resultado.values())
