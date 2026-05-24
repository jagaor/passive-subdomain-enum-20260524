"""
Módulo de scraping de RapidDNS.
Autor: Javier Garrido Ortiz

Realiza scraping de la página de resultados de RapidDNS para extraer
subdominios de la base de datos de resoluciones DNS históricas.
"""

import re
from typing import Set

import httpx

# URL base de RapidDNS para búsqueda de subdominios
RAPIDDNS_URL = "https://rapiddns.io/subdomain/{dominio}?full=1&down=1"

# Patrón para extraer subdominios de la tabla HTML
RE_SUBDOMINIO = re.compile(r"<td>([a-z0-9][a-z0-9\-\.]*\.[a-z]{2,})</td>")

# Cabeceras para simular un navegador real y evitar bloqueos básicos
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:120.0) Gecko/20100101 Firefox/120.0",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}


async def obtener_subdominios_rapiddns(dominio: str, timeout: int = 15) -> Set[str]:
    """
    Consulta RapidDNS y devuelve un set de subdominios únicos.

    Parámetros:
        dominio: Dominio objetivo (ej: example.com)
        timeout: Timeout de la petición HTTP en segundos

    Retorna:
        Set de strings con subdominios normalizados
    """
    subdominios: Set[str] = set()
    url = RAPIDDNS_URL.format(dominio=dominio)

    async with httpx.AsyncClient(
        timeout=timeout,
        follow_redirects=True,
        headers=HEADERS,
    ) as cliente:
        respuesta = await cliente.get(url)
        respuesta.raise_for_status()
        html = respuesta.text

    # Extraer todos los subdominios que aparecen en celdas <td>
    for match in RE_SUBDOMINIO.finditer(html):
        candidato = match.group(1).lower().strip()
        # Verificar que pertenece al dominio objetivo
        if candidato.endswith(f".{dominio}") or candidato == dominio:
            subdominios.add(candidato)

    return subdominios
