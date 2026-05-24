#!/usr/bin/env python3
"""
PassiveSubEnum - Enumerador pasivo de subdominios
Autor: Javier Garrido Ortiz
Fecha: 2026-05-24

Combina crt.sh, RapidDNS y Wayback Machine CDX para mapear
subdominios sin generar tráfico directo hacia el objetivo.
"""

import argparse
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich import print as rprint

from sources.crtsh import obtener_subdominios_crtsh
from sources.rapiddns import obtener_subdominios_rapiddns
from sources.wayback import obtener_subdominios_wayback
from resolver import resolver_subdominios
from reporter import guardar_json, guardar_txt, construir_tabla

VERSION = "1.0.0"
console = Console()


def parsear_argumentos() -> argparse.Namespace:
    """Define y parsea los argumentos de línea de comandos."""
    parser = argparse.ArgumentParser(
        prog="PassiveSubEnum",
        description="Enumerador pasivo de subdominios: crt.sh + RapidDNS + Wayback Machine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Ejemplo: python main.py -d example.com -o resultados -f json\n"
               "\n⚠  Solo para objetivos autorizados.",
    )
    parser.add_argument("-d", "--domain", required=True, metavar="DOMINIO",
                        help="Dominio objetivo (ej: example.com)")
    parser.add_argument("-o", "--output", metavar="FICHERO",
                        help="Nombre del fichero de salida sin extensión")
    parser.add_argument("-f", "--format", choices=["json", "txt", "ambos"],
                        default="json", help="Formato de exportación (defecto: json)")
    parser.add_argument("--no-dns", action="store_true",
                        help="Omitir resolución DNS pasiva")
    parser.add_argument("--timeout", type=int, default=15, metavar="SEG",
                        help="Timeout por fuente en segundos (defecto: 15)")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="Mostrar logs detallados")
    return parser.parse_args()


async def recopilar_subdominios(dominio: str, timeout: int, verbose: bool) -> dict:
    """
    Lanza las tres fuentes en paralelo y consolida resultados.
    Devuelve un dict con los subdominios encontrados por cada fuente.
    """
    if verbose:
        console.log(f"[cyan]Lanzando consultas para {dominio} con timeout={timeout}s")

    # Ejecución paralela de las tres fuentes
    resultados = await asyncio.gather(
        obtener_subdominios_crtsh(dominio, timeout),
        obtener_subdominios_rapiddns(dominio, timeout),
        obtener_subdominios_wayback(dominio, timeout),
        return_exceptions=True,
    )

    fuentes = {
        "crt.sh": resultados[0] if not isinstance(resultados[0], Exception) else set(),
        "RapidDNS": resultados[1] if not isinstance(resultados[1], Exception) else set(),
        "Wayback": resultados[2] if not isinstance(resultados[2], Exception) else set(),
    }

    # Informar errores sin abortar
    for nombre, res in zip(["crt.sh", "RapidDNS", "Wayback"], resultados):
        if isinstance(res, Exception):
            console.log(f"[yellow]Advertencia: {nombre} falló: {res}")

    return fuentes


def consolidar(fuentes: dict) -> dict:
    """
    Cruza los tres sets de subdominios y construye un diccionario
    subdominio -> lista de fuentes donde apareció.
    """
    consolidado: dict[str, list[str]] = {}
    for nombre_fuente, subdominios in fuentes.items():
        for sub in subdominios:
            sub = sub.lower().strip()
            if sub not in consolidado:
                consolidado[sub] = []
            consolidado[sub].append(nombre_fuente)
    return consolidado


async def main() -> None:
    args = parsear_argumentos()
    dominio = args.domain.lower().strip()
    inicio = datetime.now()

    # Cabecera
    console.rule(f"[bold cyan]PassiveSubEnum v{VERSION}  |  Javier Garrido Ortiz")
    console.print(f"  Objetivo   : [bold]{dominio}[/bold]")
    console.print(f"  Fuentes    : crt.sh, RapidDNS, Wayback CDX")
    console.print(f"  Inicio     : {inicio.strftime('%Y-%m-%d %H:%M:%S')}")
    console.print()

    # ── Recopilación ──────────────────────────────────────────────────────────
    with console.status("Consultando fuentes...", spinner="dots"):
        fuentes = await recopilar_subdominios(dominio, args.timeout, args.verbose)

    for nombre, subs in fuentes.items():
        estado = "[green]✔[/green]" if subs else "[red]✘[/red]"
        console.print(f"  [{nombre}] {estado}  {len(subs):>4} entradas brutas")

    # ── Consolidación ─────────────────────────────────────────────────────────
    console.print()
    consolidado = consolidar(fuentes)
    total_unicos = len(consolidado)
    console.print(f"  Deduplicando ... [green]✔[/green]  {total_unicos} subdominios únicos")

    # ── Resolución DNS ────────────────────────────────────────────────────────
    registros: dict[str, str] = {}
    if not args.no_dns and consolidado:
        with console.status("Resolviendo DNS...", spinner="dots"):
            registros = await resolver_subdominios(list(consolidado.keys()))
        resuelven = sum(1 for ip in registros.values() if ip)
        console.print(f"  Resolviendo DNS ... [green]✔[/green]  {resuelven} responden / {total_unicos - resuelven} no resuelven")

    console.print()

    # ── Tabla de resultados ───────────────────────────────────────────────────
    tabla = construir_tabla(consolidado, registros)
    console.print(tabla)

    # ── Exportación ───────────────────────────────────────────────────────────
    if args.output:
        meta = {
            "dominio": dominio,
            "fecha": inicio.isoformat(),
            "total": total_unicos,
            "resuelven": sum(1 for ip in registros.values() if ip),
        }
        if args.format in ("json", "ambos"):
            ruta_json = Path(args.output).with_suffix(".json")
            guardar_json(ruta_json, meta, consolidado, registros)
            console.print(f"  [green]Guardado[/green]: {ruta_json}")
        if args.format in ("txt", "ambos"):
            ruta_txt = Path(args.output).with_suffix(".txt")
            guardar_txt(ruta_txt, consolidado)
            console.print(f"  [green]Guardado[/green]: {ruta_txt}")

    # ── Footer ────────────────────────────────────────────────────────────────
    duracion = (datetime.now() - inicio).total_seconds()
    console.print(f"\n  Tiempo total: {duracion:.2f} s")
    console.rule("[yellow]⚠  USO EXCLUSIVAMENTE EDUCATIVO Y EN OBJETIVOS AUTORIZADOS")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n[red]Interrumpido por el usuario.[/red]")
        sys.exit(0)
