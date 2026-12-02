import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


def scan_directories(
    domain: str,
    wordlist: Path,
    workers: int = 50,
    timeout: float = 2.0,
    scheme: str = "http",
) -> list[dict]:
    if not wordlist.is_file():
        print(f"[!] Directory wordlist not found: {wordlist}")
        return []

    names = [line.strip().strip("/") for line in wordlist.read_text(encoding="utf-8").splitlines()
             if line.strip()]
    found: list[dict] = []

    def check(name: str) -> dict | None:
        url = f"{scheme}://{domain}/{name}"
        try:
            response = requests.get(url, timeout=timeout, allow_redirects=False)
            if response.status_code < 400:
                return {"url": url, "status": response.status_code}
        except requests.RequestException:
            return None
        return None

    with ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
        jobs = [executor.submit(check, name) for name in names]
        for future in as_completed(jobs):
            result = future.result()
            if result:
                found.append(result)
                print(f"[+] {result['status']} {result['url']}")
    return sorted(found, key=lambda item: item["url"])
