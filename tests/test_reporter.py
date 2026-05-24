"""
Tests del módulo reporter.
Autor: Javier Garrido Ortiz

Verifica la generación de ficheros de salida JSON y TXT.
"""

import json
import tempfile
from pathlib import Path

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from reporter import guardar_json, guardar_txt, construir_tabla


# Datos de prueba compartidos
CONSOLIDADO = {
    "api.example.com": ["crt.sh", "RapidDNS"],
    "auth.example.com": ["Wayback"],
    "cdn.example.com": ["crt.sh"],
}

REGISTROS = {
    "api.example.com": "93.184.216.34",
    "auth.example.com": "",
    "cdn.example.com": "1.2.3.4",
}


class TestGuardarJson:
    """Tests de la exportación JSON."""

    def test_estructura_correcta(self):
        """Verifica que el JSON generado tiene la estructura esperada."""
        meta = {"dominio": "example.com", "fecha": "2026-05-24T10:00:00",
                "total": 3, "resuelven": 2}

        with tempfile.TemporaryDirectory() as tmpdir:
            ruta = Path(tmpdir) / "resultados.json"
            guardar_json(ruta, meta, CONSOLIDADO, REGISTROS)

            datos = json.loads(ruta.read_text())

        assert "meta" in datos
        assert "subdominios" in datos
        assert datos["meta"]["dominio"] == "example.com"
        assert len(datos["subdominios"]) == 3

    def test_campos_subdominio(self):
        """Verifica que cada entrada tiene los campos correctos."""
        meta = {"dominio": "example.com", "fecha": "2026-05-24T10:00:00",
                "total": 3, "resuelven": 2}

        with tempfile.TemporaryDirectory() as tmpdir:
            ruta = Path(tmpdir) / "resultados.json"
            guardar_json(ruta, meta, CONSOLIDADO, REGISTROS)
            datos = json.loads(ruta.read_text())

        primer = datos["subdominios"][0]
        assert "subdominio" in primer
        assert "ip" in primer
        assert "fuentes" in primer
        assert "resuelve" in primer


class TestGuardarTxt:
    """Tests de la exportación TXT."""

    def test_genera_una_linea_por_subdominio(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            ruta = Path(tmpdir) / "subs.txt"
            guardar_txt(ruta, CONSOLIDADO)
            lineas = [l for l in ruta.read_text().splitlines() if l]

        assert len(lineas) == 3
        assert "api.example.com" in lineas
        assert "auth.example.com" in lineas

    def test_ordenado_alfabeticamente(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            ruta = Path(tmpdir) / "subs.txt"
            guardar_txt(ruta, CONSOLIDADO)
            lineas = [l for l in ruta.read_text().splitlines() if l]

        assert lineas == sorted(lineas)


class TestConstruirTabla:
    """Tests de la construcción de la tabla Rich."""

    def test_devuelve_tabla_rich(self):
        from rich.table import Table
        tabla = construir_tabla(CONSOLIDADO, REGISTROS)
        assert isinstance(tabla, Table)

    def test_tabla_con_datos_vacios(self):
        from rich.table import Table
        tabla = construir_tabla({}, {})
        assert isinstance(tabla, Table)
