#!/usr/bin/env python3
"""Phantom Recon - a small, modular command-line reconnaissance toolkit."""

import argparse
import html
import json
import socket
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from ReconTools.PortScanner import scan_ports
from ReconTools.directory import scan_directories
from ReconTools.subdomain import scan_subdomains
from ReconTools.whois import lookup_whois


def normalize_target(value: str) -> str:
    value = value.strip()
    if "://" in value:
        from urllib.parse import urlparse

        value = urlparse(value).hostname or value
    return value.rstrip(".").lower()


def parse_ports(value: str) -> list[int]:
    result: set[int] = set()
    for item in value.split(","):
        item = item.strip()
        if "-" in item:
            first, last = (int(part) for part in item.split("-", 1))
            if not 1 <= first <= last <= 65535:
                raise argparse.ArgumentTypeError("port range must be between 1 and 65535")
            result.update(range(first, last + 1))
        else:
            port = int(item)
            if not 1 <= port <= 65535:
                raise argparse.ArgumentTypeError("port range must be between 1 and 65535")
            result.add(port)
    return sorted(result)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="phantom",
        description="Authorized reconnaissance and reporting for one target.",
    )
    parser.add_argument("target", help="hostname or IP address")
    parser.add_argument("-p", "--ports", nargs="?", const="common", metavar="PORTS",
                        help="ports to scan: common, all, or ranges (for example 20-25,80,443)")
    parser.add_argument("--whois", action="store_true", help="look up WHOIS data")
    parser.add_argument("--subdomains", action="store_true", help="enumerate subdomains")
    parser.add_argument("--directories", action="store_true", help="enumerate web directories")
    parser.add_argument("--threads", type=int, default=50, help="worker threads (default: 50)")
    parser.add_argument("--timeout", type=float, default=2.0, help="network timeout in seconds")
    parser.add_argument("--scheme", choices=("http", "https"), default="https",
                        help="web scheme for directory checks (default: https)")
    parser.add_argument("--subdomain-wordlist", metavar="PATH")
    parser.add_argument("--directory-wordlist", metavar="PATH")
    parser.add_argument("--json", metavar="PATH", help="write the report as JSON")
    parser.add_argument("--html", metavar="PATH", help="write the report as HTML")
    return parser


def resolve_target(target: str) -> str:
    try:
        return socket.gethostbyname(target)
    except socket.gaierror as exc:
        raise SystemExit(f"Could not resolve target '{target}': {exc}") 


def json_report(report: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")


def html_report(report: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows: list[str] = []
    for module, result in report["results"].items():
        rows.append(f"<h2>{html.escape(module)}</h2>")
        if isinstance(result, list):
            if not result:
                rows.append("<p>No findings.</p>")
            else:
                rows.append("<table><thead><tr><th>Value</th></tr></thead><tbody>")
                for item in result:
                    rows.append(f"<tr><td>{html.escape(str(item))}</td></tr>")
                rows.append("</tbody></table>")
        else:
            rows.append(f"<pre>{html.escape(json.dumps(result, indent=2, ensure_ascii=False))}</pre>")

    document = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Phantom Recon Report</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem;color:#172033}}
table{{border-collapse:collapse}}th,td{{border:1px solid #ccd4e0;padding:.45rem .7rem;text-align:left}}
th{{background:#eef2f7}}pre{{background:#f6f8fa;padding:1rem;overflow:auto}}</style>
</head><body><h1>Phantom Recon Report</h1>
<p><strong>Target:</strong> {html.escape(report['target'])}<br>
<strong>Resolved address:</strong> {html.escape(report['resolved_address'])}<br>
<strong>Generated:</strong> {html.escape(report['generated_at'])}</p>
{''.join(rows)}</body></html>
"""
    path.write_text(document, encoding="utf-8")


def main(argv: Iterable[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    target = normalize_target(args.target)
    resolved = resolve_target(target)

    if not any((args.ports, args.whois, args.subdomains, args.directories)):
        args.ports = "common"

    report = {
        "target": target,
        "resolved_address": resolved,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "results": {},
    }

    print(f"Phantom Recon | {target} ({resolved})")
    print("Only run recon against systems you own or are authorized to test.\n")

    if args.ports:
        try:
            if args.ports == "common":
                ports = [20, 21, 22, 23, 25, 53, 80, 110, 143, 389, 443, 445, 465,
                         587, 993, 995, 1433, 1521, 3306, 3389, 5900, 8080, 8443, 27017]
            elif args.ports == "all":
                ports = list(range(1, 65536))
            else:
                ports = parse_ports(args.ports)
        except (ValueError, argparse.ArgumentTypeError) as exc:
            parser.error(str(exc))
        open_ports = scan_ports(target, ports, args.threads, args.timeout)
        report["results"]["open_ports"] = [
            {"port": port, "service": service} for port, service in open_ports
        ]
        print(f"[ports] {len(open_ports)} open port(s)")

    if args.whois:
        raw = lookup_whois(target)
        report["results"]["whois"] = raw or {"error": "WHOIS lookup failed"}
        print("[whois] complete")

    if args.subdomains:
        words = args.subdomain_wordlist or str(
            Path(__file__).parent / "ReconTools" / "wordlists" / "subdomain.txt"
        )
        found = scan_subdomains(target, Path(words), args.threads, args.timeout)
        report["results"]["subdomains"] = found
        print(f"[subdomains] {len(found)} finding(s)")

    if args.directories:
        words = args.directory_wordlist or str(
            Path(__file__).parent / "ReconTools" / "wordlists" / "directory.txt"
        )
        found = scan_directories(target, Path(words), args.threads, args.timeout, args.scheme)
        report["results"]["directories"] = found
        print(f"[directories] {len(found)} finding(s)")

    if args.json:
        json_report(report, Path(args.json))
        print(f"[report] JSON: {Path(args.json).resolve()}")
    if args.html:
        html_report(report, Path(args.html))
        print(f"[report] HTML: {Path(args.html).resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
