"""
Módulo de consulta a crt.sh (Certificate Transparency Logs).
Autor: Javier Garrido Ortiz

Consulta la API JSON pública de crt.sh para obtener todos los subdominios
registrados en los logs de transparencia de certificados TLS/SSL.
"""

import re
from typing import Set

import httpx

# URL base de la API JSON de crt.sh
CRTSH_URL = "https://crt.sh/"

# Expresión regular para validar nombres de dominio básicos
RE_DOMINIO = re.compile(r"^[a-z0-9*][a-z0-9\-\.]*\.[a-z]{2,}$")


def _normalizar_nombre(nombre: str, dominio_base: str) -> str | None:
    """
    Limpia y valida un nombre de subdominio.
    Descarta wildcards, IPs y entradas que no pertenezcan al dominio base.
    """
    nombre = nombre.lower().strip().lstrip("*.").strip()
    if not nombre:
        return None
    if not nombre.endswith(f".{dominio_base}") and nombre != dominio_base:
        return None
    if not RE_DOMINIO.match(nombre):
        return None
    return nombre


async def obtener_subdominios_crtsh(dominio: str, timeout: int = 15) -> Set[str]:
    """
    Consulta la API de crt.sh y devuelve un set de subdominios únicos.

    Parámetros:
        dominio: Dominio objetivo (ej: example.com)
        timeout: Timeout de la petición HTTP en segundos

    Retorna:
        Set de strings con subdominios normalizados
    """
    subdominios: Set[str] = set()
    params = {"q": f"%.{dominio}", "output": "json"}

    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as cliente:
        respuesta = await cliente.get(CRTSH_URL, params=params)
        respuesta.raise_for_status()

        datos = respuesta.json()

        for entrada in datos:
            # El campo name_value puede contener varios nombres separados por \n
            nombres_raw = entrada.get("name_value", "")
            for nombre in nombres_raw.split("\n"):
                normalizado = _normalizar_nombre(nombre, dominio)
                if normalizado:
                    subdominios.add(normalizado)

            # El campo common_name también puede contener subdominios
            cn = entrada.get("common_name", "")
            normalizado_cn = _normalizar_nombre(cn, dominio)
            if normalizado_cn:
                subdominios.add(normalizado_cn)

    return subdominios
