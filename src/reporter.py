"""
Módulo de generación de informes.
Autor: Javier Garrido Ortiz

Genera la tabla Rich para consola, exporta resultados a JSON estructurado
y a fichero TXT (lista limpia de subdominios).
"""

import json
from pathlib import Path
from typing import Dict, List

from rich.table import Table
from rich import box

# Abreviatura de fuentes para la columna de la tabla
ABREV_FUENTE = {
    "crt.sh": "C",
    "RapidDNS": "R",
    "Wayback": "W",
}


def construir_tabla(consolidado: Dict[str, List[str]], registros: Dict[str, str]) -> Table:
    """
    Construye una tabla Rich con los subdominios encontrados.

    Parámetros:
        consolidado: Dict subdominio -> lista de fuentes
        registros:   Dict subdominio -> IP (vacío si no resuelve)

    Retorna:
        Objeto Table de Rich listo para imprimir
    """
    tabla = Table(
        title="Subdominios encontrados",
        box=box.ROUNDED,
        show_lines=False,
        header_style="bold cyan",
    )
    tabla.add_column("Subdominio", style="white", min_width=35)
    tabla.add_column("IP", style="yellow", min_width=15)
    tabla.add_column("Fuentes", style="green", min_width=8)

    # Ordenar alfabéticamente para facilitar la lectura
    for sub in sorted(consolidado.keys()):
        ip = registros.get(sub, "") or "-"
        fuentes_abrev = ",".join(ABREV_FUENTE.get(f, f[0]) for f in consolidado[sub])
        # Resaltar subdominios que no resuelven en gris
        estilo_sub = "dim" if ip == "-" else "white"
        tabla.add_row(sub, ip, fuentes_abrev, style=estilo_sub)

    return tabla


def guardar_json(
    ruta: Path,
    meta: dict,
    consolidado: Dict[str, List[str]],
    registros: Dict[str, str],
) -> None:
    """
    Exporta los resultados a un fichero JSON estructurado.

    Parámetros:
        ruta:        Ruta del fichero de salida
        meta:        Metadatos del escaneo (dominio, fecha, totales)
        consolidado: Dict subdominio -> fuentes
        registros:   Dict subdominio -> IP
    """
    subdominios_lista = []
    for sub in sorted(consolidado.keys()):
        ip = registros.get(sub, "") or None
        subdominios_lista.append({
            "subdominio": sub,
            "ip": ip,
            "fuentes": consolidado[sub],
            "resuelve": bool(ip),
        })

    salida = {"meta": meta, "subdominios": subdominios_lista}

    ruta.write_text(json.dumps(salida, indent=2, ensure_ascii=False), encoding="utf-8")


def guardar_txt(ruta: Path, consolidado: Dict[str, List[str]]) -> None:
    """
    Exporta los subdominios a un fichero TXT, uno por línea.
    Formato compatible con herramientas como httpx, nuclei, etc.

    Parámetros:
        ruta:        Ruta del fichero de salida
        consolidado: Dict subdominio -> fuentes (solo usamos las claves)
    """
    contenido = "\n".join(sorted(consolidado.keys()))
    ruta.write_text(contenido + "\n", encoding="utf-8")
