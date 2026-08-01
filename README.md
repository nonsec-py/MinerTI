# MinerTI — OSINT Persona Mining Console

A Python recon workbench that mines realistic **synthetic personas**
for OSINT research, dataset building and investigation training.
Styled as a secure terminal with an encrypted boot sequence.

> **IMPORTANT**: Every persona is randomly mined synthetic data. No real
> person, address, phone or ID corresponds to the mined values. The tool
> is designed for research, education and controlled testing environments.
> It does not collect or store real personal information.

---

## Structure

```
identity_panel/
├── main.py                 # Interactive console (entry point)
├── examples.py             # Programmatic usage examples for every module
├── config.py               # Constants, countries dataset, dirs, logging
├── modules/
│   ├── __init__.py         # Re-exports the public classes
│   ├── boot.py             # Secure-tunnel boot animation
│   ├── generator.py        # IdentityGenerator - persons, IDs, cards, IP, assets
│   ├── synthworld.py       # SynthWorld - families, communities, graphs
│   ├── ml_predictor.py     # MLPredictor - origin-country prediction
│   ├── crypto.py           # CryptoManager - encryption + masking
│   └── exporter.py         # Exporter - JSON, CSV, SQLite, Excel, PDF
├── data/
│   ├── state.json          # Persisted state (persons / families / communities)
│   ├── models/             # Persisted ML model (joblib)
│   └── logs/               # Rotating logs
├── exports/                # Exported files
├── requirements.txt
├── pyproject.toml          # ruff config
└── .venv/                  # Virtual environment (ignored by git)
```

## Setup

Requires **Python 3.11+**.

```powershell
cd identity_panel
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Usage

### Interactive console

```powershell
.\.venv\Scripts\python.exe main.py
```

Sections: Identity Intelligence, Social Structure, Analysis & ML, Export,
Security, Data & State. On startup a secure boot animation plays
(matrix rain + secure tunnel negotiation) before the boxed main menu.

### Programmatic examples

```powershell
.\.venv\Scripts\python.exe examples.py
```

### As a library

```python
from modules import IdentityGenerator

gen = IdentityGenerator()
person = gen.generate("ES")
print(person["personal"]["full_name"])
```

---

## Modules

### IdentityGenerator (`modules/generator.py`)
Complete personas with:
- **15 countries**: ES, CO, MX, AR, CL, PE, US, UK, FR, DE, IT, BR, JP, CN, IN.
- **National IDs with real checksums**: DNI-ES (mod 23), RUT-CL (mod 11),
  CPF-BR, ID Card-CN, Aadhaar-IN (Verhoeff), Codice Fiscale-IT.
- **Luhn-valid bank cards** (verified 2000/2000).
- **Regional coherence**: city, state/region, postal code and email domain
  all match the country; local ISP, IP range and vehicle brands per country.
- **Rich profile**: physical data (blood type, height, weight), occupation,
  education, marital status, family (father, mother, spouse, children),
  digital footprint (IPv4, IPv6, ISP, MAC, user agent) and assets
  (properties with value in local currency, vehicles with local plates).

### SynthWorld (`modules/synthworld.py`)
- **Families**: shared surname, explicit parent/spouse/sibling edges (O(n)),
  consistent ages and the parents' family block points to real children.
- **Communities**: several interconnected families with bounded neighbour
  links (O(n)).
- **Connection graph export** to JSON (nodes + edges) or CSV (edge list).

### MLPredictor (`modules/ml_predictor.py`)
- RandomForest with **cross-validation** and joblib persistence.
- Trained on identities from `IdentityGenerator` (train/predict consistency).
- `predict_from_identity()` returns real probabilities plus top-3.

### CryptoManager (`modules/crypto.py`)
- Fernet encryption with PBKDF2-HMAC-SHA256 key derivation.
- `encrypt_str`/`decrypt_str`, file encryption and full **masking** of
  sensitive data: names, IDs, emails, phones, cards, IP, MAC, family, plates.

### Exporter (`modules/exporter.py`)
- JSON, CSV, SQLite, Excel (openpyxl) and PDF (fpdf2) with lazy imports.
- `generate_report()` aggregates statistics (countries, regions, genders,
  cards).

---

## What changed vs. the original DeepSeek scripts

| Original problem                        | Solution |
| --------------------------------------- | -------- |
| 9 isolated scripts with duplicated code | Modular package with a single `config.py` |
| Generic `random_*` names                | Domain names (`IdentityGenerator`, `Exporter`…) |
| IDs with invalid checksums              | Real verification algorithms (validated) |
| Cards without Luhn validity             | Luhn-checked generation |
| ML trained on inconsistent data         | Data mined by the same generator |
| No documentation / examples             | Docstrings, `README.md`, `examples.py` |
| No tests                                | Smoke tests (`smoke_test.py`, `panel_test.py`) |
| No types / style                        | Type hints, clean `ruff` |
| No logging                              | Rotating logs in `data/logs/` |

## Tests

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe examples.py
.\.venv\Scripts\python.exe main.py
```

## Security

- No hardcoded secrets: the encryption key comes from the `ENCRYPTION_KEY`
  environment variable; if unset, a random key is generated once and stored
  in `data/.enc_key` (git-ignored) so encrypted artifacts stay decryptable.
- Sensitive data is masked before export.
- Authenticated encryption (Fernet/AES) for data at rest.
- Synthetic data only: no real personal information is stored.
