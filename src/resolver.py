"""
Módulo de resolución DNS pasiva.
Autor: Javier Garrido Ortiz

Realiza resolución DNS de los subdominios encontrados usando el resolver
del sistema operativo. No contacta directamente con los servidores
de nombres del objetivo, solo consulta el caché local y los resolvers
configurados en el sistema (ej: 8.8.8.8, 1.1.1.1).
"""

import asyncio
import socket
from typing import Dict, List

# Número máximo de resoluciones paralelas para no saturar el resolver
MAX_CONCURRENCIA = 50


async def _resolver_uno(subdominio: str, semaforo: asyncio.Semaphore) -> tuple[str, str]:
    """
    Resuelve un único subdominio de forma asíncrona.

    Parámetros:
        subdominio: FQDN a resolver
        semaforo: Semáforo para limitar la concurrencia

    Retorna:
        Tupla (subdominio, ip) donde ip es vacío si no resuelve
    """
    async with semaforo:
        try:
            loop = asyncio.get_event_loop()
            # Usamos run_in_executor para no bloquear el event loop con socket
            info = await loop.run_in_executor(
                None,
                lambda: socket.getaddrinfo(subdominio, None, socket.AF_INET),
            )
            ip = info[0][4][0] if info else ""
            return subdominio, ip
        except (socket.gaierror, OSError):
            return subdominio, ""


async def resolver_subdominios(subdominios: List[str]) -> Dict[str, str]:
    """
    Resuelve una lista de subdominios en paralelo con concurrencia limitada.

    Parámetros:
        subdominios: Lista de FQDNs a resolver

    Retorna:
        Dict subdominio -> ip (cadena vacía si no resuelve)
    """
    semaforo = asyncio.Semaphore(MAX_CONCURRENCIA)
    tareas = [_resolver_uno(sub, semaforo) for sub in subdominios]
    resultados = await asyncio.gather(*tareas)
    return dict(resultados)
