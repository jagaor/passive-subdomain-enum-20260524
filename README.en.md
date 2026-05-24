![banner](docs/banner.png)

## Architecture

![architecture](docs/architecture.png)

## Demo

![demo](docs/demo.png)

> 🇪🇸 Lee esto en [español](README.md)

# PassiveSubEnum 🔍

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python)](https://www.python.org/)
[![License MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![OSINT](https://img.shields.io/badge/Category-OSINT-orange)](#)
[![Status](https://img.shields.io/badge/Status-Stable-brightgreen)](#)

> **Passive subdomain enumeration by crossing crt.sh, RapidDNS and Wayback Machine — without sending a single packet to the target.**

---

## Table of Contents

1. [Description](#description)
2. [Motivation](#motivation)
3. [Architecture](#architecture)
4. [Data sources](#data-sources)
5. [Installation](#installation)
6. [Usage](#usage)
7. [Real examples](#real-examples)
8. [Output format](#output-format)
9. [OSINT & MITRE ATT&CK](#osint--mitre-attck)
10. [Tests](#tests)
11. [Ethical considerations](#ethical-considerations)
12. [Contributing](#contributing)
13. [License](#license)

---

## Description

**PassiveSubEnum** is an open-source passive reconnaissance CLI tool that automates subdomain enumeration by combining three complementary public sources:

- **crt.sh** — TLS/SSL certificate transparency logs
- **RapidDNS** — historical DNS resolution database
- **Wayback Machine CDX API** — URLs archived by the Internet Archive

By crossing and deduplicating the three sources, PassiveSubEnum maximises coverage of known subdomains without generating **any direct traffic towards the target**, fully respecting the boundaries of passive reconnaissance.

---

## Motivation

During security audits and Bug Bounty reconnaissance phases, the first question is always: *what is the real attack surface of this domain?* Active tools like `nmap` or `amass` in active mode are noisy and can trigger the target's IDS. The passive alternative — querying open sources — provides a surprisingly complete picture with minimal legal and operational risk.

PassiveSubEnum was built to solve that problem in a fast, combined and reproducible way.

---

## Architecture

```mermaid
graph TD
  A[Target domain] --> B[Async orchestrator]
  B --> C[crt.sh API]
  B --> D[RapidDNS scraper]
  B --> E[Wayback CDX API]
  C --> F[Parser & dedup]
  D --> F
  E --> F
  F --> G[Passive DNS validator]
  G --> H[Reporter]
  H --> I[Rich table / JSON / TXT]
```

All modules run in parallel using `asyncio` + `httpx`. The flow is:

1. The orchestrator fires all three queries simultaneously.
2. Each module parses its response and returns a normalised `set` of subdomains.
3. The deduplicator merges the three sets and tags the origin of each result.
4. The DNS validator queries only public cached records (no packets to the target).
5. The reporter generates console output (Rich table) and optionally exports to JSON or TXT.

---

## Data sources

| Source | Endpoint | Type | Free limit |
|---|---|---|---|
| crt.sh | `https://crt.sh/?q=%25.DOMAIN&output=json` | JSON API | No key needed |
| RapidDNS | `https://rapiddns.io/subdomain/DOMAIN?full=1` | HTML scraping | No key needed |
| Wayback CDX | `http://web.archive.org/cdx/search/cdx?...` | JSON API | No key needed |

No API keys required. All sources are publicly accessible.

---

## Installation

### Prerequisites

- Python 3.11 or higher
- `pip` or `pipenv`

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/javier-garrido-ortiz/passive-subdomain-enum.git
cd passive-subdomain-enum

# 2. Create a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate          # Windows

# 3. Install dependencies
pip install -r requirements.txt
```

### Verify installation

```bash
python src/main.py --help
```

---

## Usage

```
usage: main.py [-h] -d DOMAIN [-o OUTPUT] [-f {json,txt}] [--no-dns] [--timeout SEC] [-v]

Required arguments:
  -d, --domain DOMAIN      Target domain (e.g. example.com)

Optional arguments:
  -o, --output FILE        Output file path (without extension)
  -f, --format {json,txt}  Export format (default: json)
  --no-dns                 Skip passive DNS resolution
  --timeout SEC            Per-source timeout in seconds (default: 15)
  -v, --verbose            Show detailed logs
  -h, --help               Show this help message
```

---

## Real examples

### Basic scan with console output

```bash
python src/main.py -d example.com
```

### Export to JSON

```bash
python src/main.py -d example.com -o results -f json
```

### Export to TXT (clean list for use with other tools)

```bash
python src/main.py -d example.com -o subdomains -f txt
```

### Enumerate only, skip DNS resolution

```bash
python src/main.py -d example.com --no-dns
```

### Chain with other tools

```bash
# Feed the list to httpx to check live web services
python src/main.py -d example.com -o subs -f txt && cat subs.txt | httpx -silent
```

---

## Output format

### JSON (`results.json`)

```json
{
  "meta": {
    "domain": "example.com",
    "date": "2026-05-24T10:32:11",
    "total": 47,
    "resolving": 41
  },
  "subdomains": [
    {
      "subdomain": "api.example.com",
      "ip": "93.184.216.34",
      "sources": ["crt.sh", "RapidDNS", "Wayback"],
      "resolves": true
    }
  ]
}
```

### TXT (`subdomains.txt`)

```
api.example.com
auth.example.com
cdn.example.com
...
```

---

## OSINT & MITRE ATT&CK

This tool implements techniques described in the **MITRE ATT&CK for Enterprise** framework:

| Technique | ID | Description |
|---|---|---|
| Gather Victim Network Information | T1590 | Collecting network information about the target |
| DNS / Passive DNS | T1590.002 | Using historical and passive DNS records |
| Search Open Technical Databases | T1596 | Querying open technical databases |
| Digital Certificates | T1596.003 | Leveraging certificate transparency logs |

Reference: [https://attack.mitre.org/techniques/T1590/](https://attack.mitre.org/techniques/T1590/)

---

## Tests

```bash
# Run the full test suite
pytest tests/ -v

# With coverage
pytest tests/ -v --cov=src --cov-report=term-missing
```

Tests use mocked responses to avoid depending on external connectivity.

---

## Ethical considerations

> ⚠️ **IMPORTANT NOTICE**
>
> PassiveSubEnum is designed **exclusively** for:
> - Security audits on your own systems or with the written permission of the owner.
> - Bug Bounty programmes where the domain is in scope.
> - Educational and research purposes in controlled environments.
>
> Using this tool against systems without explicit authorisation may constitute a criminal offence under applicable law (CFAA in the US, Computer Misuse Act in the UK, art. 197 bis of the Spanish Penal Code, etc.). The author accepts no responsibility for misuse.

---

## Contributing

1. Fork the repository.
2. Create a branch: `git checkout -b feat/new-source`
3. Make your changes and add tests.
4. Open a Pull Request describing the changes.

Suggestions welcome: new sources (VirusTotal, SecurityTrails, AlienVault OTX), CSV export, Shodan integration...

---

## License

Distributed under the **MIT** License. See [LICENSE](LICENSE) for details.

---

*Developed by [Javier Garrido Ortiz](https://github.com/javier-garrido-ortiz) — DAM Technician · Master's in Cybersecurity*
