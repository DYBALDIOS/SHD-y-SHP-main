"""
Escáner de red utilizando Nmap.

Detecta:
- IP
- Hostname
- Dirección MAC (cuando está disponible)
- Estado
- Puertos abiertos
"""

import ipaddress
import socket
import nmap


def obtener_hostname(ip: str) -> str:
    """Obtiene el hostname mediante resolución DNS inversa."""
    try:
        return socket.gethostbyaddr(ip)[0]
    except Exception:
        return "desconocido"


def escanear_red(red: str) -> list:
    """
    Escanea una red en formato CIDR.
    Ejemplo:
        192.168.1.0/24
    """

    # Validar formato de red
    ipaddress.ip_network(red, strict=False)

    dispositivos = []

    scanner = nmap.PortScanner()

    # Descubrir equipos activos
    scanner.scan(
        hosts=red,
        arguments="-sn"
    )

    for host in scanner.all_hosts():

        hostname = obtener_hostname(host)

        estado = scanner[host].state()

        mac = "desconocida"

        if "addresses" in scanner[host]:
            mac = scanner[host]["addresses"].get("mac", "desconocida")

        puertos = []

        if "tcp" in scanner[host]:
            for puerto, info in scanner[host]["tcp"].items():
                if info["state"] == "open":
                    puertos.append(puerto)

        dispositivos.append({
            "ip": host,
            "hostname": hostname,
            "mac": mac,
            "tipo": "desconocido",
            "sistema": "desconocido",
            "estado": "activo" if estado == "up" else "inactivo",
            "puertos": puertos
        })

    return dispositivos