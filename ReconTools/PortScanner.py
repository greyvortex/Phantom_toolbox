import socket
from concurrent.futures import ThreadPoolExecutor, as_completed

common_services = {
    20: "FTP Data",21: "FTP Control",22: "SSH",23: "Telnet",25: "SMTP",53: "DNS",67: "DHCP Server",68: "DHCP Client",
    69: "TFTP",80: "HTTP",110: "POP3",123: "NTP",135: "RPC",137: "NetBIOS Name",138: "NetBIOS Datagram",
    139: "NetBIOS Session",143: "IMAP",161: "SNMP",162: "SNMP Trap",389: "LDAP",443: "HTTPS",445: "SMB",
    465: "SMTP (SSL)",514: "Syslog",587: "SMTP (TLS)",636: "LDAP (SSL)",993: "IMAPS",995: "POP3S",
    1433: "MS SQL Server",1521: "Oracle Database",1723: "PPTP VPN",3306: "MySQL",3389: "RDP",5900: "VNC",
    8080: "HTTP Proxy",8443: "HTTPS Proxy",9200: "Elasticsearch",27017: "MongoDB"
}

ports = list(common_services.keys())


def _scan_one(target: str, port: int, timeout: float) -> tuple[int, str] | None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        if sock.connect_ex((target, port)) == 0:
            return port, common_services.get(port, "Unknown")
    return None


def scan_ports(
    target: str,
    port_list: list[int],
    workers: int = 50,
    timeout: float = 1.0,
) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    with ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
        jobs = {executor.submit(_scan_one, target, port, timeout): port for port in port_list}
        for future in as_completed(jobs):
            result = future.result()
            if result:
                found.append(result)
                print(f"[+] {result[0]} open | {result[1]}")
    return sorted(found)
