# Phantom Recon

Phantom Recon is a small, concurrent Python CLI for authorized reconnaissance:

- TCP port discovery
- WHOIS lookup
- DNS subdomain enumeration
- HTTP/HTTPS directory discovery
- JSON and standalone HTML reports

## Safety

Use this tool only on systems you own or have written permission to test. Keep thread counts and timeouts appropriate for the target.

## Install

```powershell
py -m pip install -r requirements.txt
```

## Usage

```powershell
py phantom.py example.com
py phantom.py example.com --ports 22,80,443
py phantom.py example.com --ports 1-1024 --whois --subdomains --directories
py phantom.py example.com --ports all --json report.json --html report.html
```

`Recon.py` remains a backward-compatible entry point.

## Options

| Option | Purpose |
|---|---|
| `--ports common\|all\|RANGES` | Scan common ports, all 65,535 ports, or a list/range |
| `--whois` | Retrieve raw WHOIS response data |
| `--subdomains` | Resolve names from the subdomain wordlist |
| `--directories` | Probe paths from the directory wordlist |
| `--scheme http\|https` | Choose the directory scan scheme |
| `--threads N` | Set concurrent workers |
| `--timeout SECONDS` | Set network timeout |
| `--subdomain-wordlist PATH` | Use a custom subdomain wordlist |
| `--directory-wordlist PATH` | Use a custom directory wordlist |
| `--json PATH` | Write a machine-readable JSON report |
| `--html PATH` | Write a standalone HTML report |
