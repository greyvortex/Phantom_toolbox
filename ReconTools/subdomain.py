import socket
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


def scan_subdomains(
    domain: str,
    wordlist: Path,
    workers: int = 50,
    timeout: float = 2.0,
) -> list[str]:
    if not wordlist.is_file():
        print(f"[!] Subdomain wordlist not found: {wordlist}")
        return []

    names = [line.strip() for line in wordlist.read_text(encoding="utf-8").splitlines() if line.strip()]
    found: list[str] = []

    def check(name: str) -> str | None:
        host = f"{name}.{domain}"
        try:
            socket.gethostbyname(host)
            return host
        except socket.gaierror:
            return None

    with ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
        jobs = [executor.submit(check, name) for name in names]
        for future in as_completed(jobs):
            host = future.result()
            if host:
                found.append(host)
                print(f"[+] Found: {host}")
    return sorted(found)