"""
Módulo de consulta a la API CDX de Wayback Machine.
Autor: Javier Garrido Ortiz

Usa la API CDX de Internet Archive para obtener todas las URLs archivadas
del dominio objetivo y extrae subdominios únicos de ellas.
"""

import re
from typing import Set
from urllib.parse import urlparse

import httpx

# Endpoint CDX de Wayback Machine
# matchType=domain captura el dominio completo y todos sus subdominios
WAYBACK_CDX_URL = "http://web.archive.org/cdx/search/cdx"

# Expresión regular para validar subdominios extraídos de URLs
RE_SUBDOMINIO = re.compile(r"^[a-z0-9][a-z0-9\-\.]*\.[a-z]{2,}$")


def _extraer_subdominio(url: str, dominio_base: str) -> str | None:
    """
    Extrae el subdominio de una URL y verifica que pertenezca al dominio base.

    Parámetros:
        url: URL completa (ej: https://api.example.com/path)
        dominio_base: Dominio raíz (ej: example.com)

    Retorna:
        Subdominio normalizado o None si no es válido
    """
    try:
        parsed = urlparse(url)
        host = parsed.netloc or parsed.path
        # Eliminar puerto si lo hubiera
        host = host.split(":")[0].lower().strip()
        if not host:
            return None
        if not (host.endswith(f".{dominio_base}") or host == dominio_base):
            return None
        if not RE_SUBDOMINIO.match(host):
            return None
        return host
    except Exception:
        return None


async def obtener_subdominios_wayback(dominio: str, timeout: int = 15) -> Set[str]:
    """
    Consulta la API CDX de Wayback Machine y devuelve subdominios únicos.

    Parámetros:
        dominio: Dominio objetivo (ej: example.com)
        timeout: Timeout de la petición HTTP en segundos

    Retorna:
        Set de strings con subdominios normalizados
    """
    subdominios: Set[str] = set()

    params = {
        "url": f"*.{dominio}",
        "matchType": "domain",
        "output": "json",
        "fl": "original",          # Solo queremos la columna de URL original
        "collapse": "urlkey",      # Colapsar URLs duplicadas
        "limit": "10000",          # Máximo de resultados
    }

    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as cliente:
        respuesta = await cliente.get(WAYBACK_CDX_URL, params=params)
        respuesta.raise_for_status()

        datos = respuesta.json()

        # La primera fila es la cabecera ["original"], la saltamos
        for fila in datos[1:]:
            if fila and len(fila) >= 1:
                url = fila[0]
                sub = _extraer_subdominio(url, dominio)
                if sub:
                    subdominios.add(sub)

    return subdominios
