# MinerTI

**OSINT Persona Mining Console** - A Python workbench that generates realistic **synthetic personas** for OSINT research, dataset building and investigation training. It features a secure boot animation and a boxed command-line menu.

> **Important**: Every persona is randomly generated synthetic data. No real person, address, phone number or ID corresponds to the mined values. The tool is designed for research, education and controlled testing environments only. It does not collect or store real personal information.

**Read this guide in Spanish**: [README.es.md](README.es.md)

---

## Requirements

- **Python 3.11+**
- Windows, macOS or Linux (PowerShell examples below)
- Git (to clone the repository)

## Download

### Clone with Git

```powershell
git clone https://github.com/nonsec-py/MinerTI.git
cd MinerTI
```

### Download ZIP

1. Go to https://github.com/nonsec-py/MinerTI
2. Click the green **Code** button
3. Select **Download ZIP**
4. Extract the folder and open a terminal inside it

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

On macOS/Linux activate with `source .venv/bin/activate`.

## Usage

### Interactive console

```powershell
.\.venv\Scripts\python.exe main.py
```

On startup a secure boot animation plays (matrix rain + tunnel negotiation). Then the boxed main menu appears with these sections:

- **Identity Intelligence** - mine a single person or a batch
- **Social Structure** - families, communities and connection graphs
- **Analysis & ML** - dataset statistics and origin-country prediction
- **Export** - JSON, CSV, SQLite, Excel, PDF and statistical reports
- **Security** - masking, encryption and decryption
- **Data & State** - browse, save, load and wipe data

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

## Features

### IdentityGenerator (`modules/generator.py`)

Complete personas with:

- **15 countries**: ES, CO, MX, AR, CL, PE, US, UK, FR, DE, IT, BR, JP, CN, IN
- **Valid national IDs**: DNI-ES (mod 23), RUT-CL (mod 11), CPF-BR, ID Card-CN, Aadhaar-IN (Verhoeff), Codice Fiscale-IT
- **Luhn-valid bank cards** (verified 2000/2000)
- **Regional coherence**: city, region, postal code, email domain, ISP, IP range and vehicle brands all match the country
- **Rich profile**: physical data, occupation, education, marital status, family, digital footprint (IPv4, IPv6, MAC, user agent) and assets (properties, vehicles)

### SynthWorld (`modules/synthworld.py`)

- **Families**: shared surname, explicit relationships and consistent ages
- **Communities**: several interconnected families with bounded neighbor links
- **Connection graph export** to JSON (nodes + edges) or CSV (edge list)

### MLPredictor (`modules/ml_predictor.py`)

- RandomForest with cross-validation and joblib persistence
- Trained on identities from `IdentityGenerator` (train/predict consistency)
- `predict_from_identity()` returns real probabilities plus top-3

### CryptoManager (`modules/crypto.py`)

- Fernet encryption with PBKDF2-HMAC-SHA256 key derivation
- String and file encryption, plus full **masking** of sensitive fields

### Exporter (`modules/exporter.py`)

- JSON, CSV, SQLite, Excel (openpyxl) and PDF (fpdf2) with lazy imports
- `generate_report()` aggregates statistics (countries, regions, genders, cards)

## Data and state

Runtime files are stored under `data/`:

- `state.json` - saved identities, families and communities
- `models/` - persisted ML model (joblib)
- `logs/` - rotating logs
- `data/.enc_key` - local encryption key (auto-generated, never committed)

Exported files go to `exports/`.

## Security

- **No hardcoded secrets**: the encryption key comes from the `ENCRYPTION_KEY` environment variable. If unset, a random key is generated once and stored in `data/.enc_key` (git-ignored) so encrypted artifacts stay decryptable.
- Sensitive data is **masked** before export.
- **Authenticated encryption** (Fernet/AES) for data at rest.
- **Synthetic data only**: no real personal information is stored.

## Tests

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe examples.py
.\.venv\Scripts\python.exe main.py
```

## Project structure

```
MinerTI/
├── main.py                 # Interactive console (entry point)
├── examples.py             # Programmatic usage examples
├── config.py               # Constants, countries dataset, dirs, logging
├── modules/
│   ├── __init__.py         # Re-exports the public classes
│   ├── boot.py             # Secure-tunnel boot animation
│   ├── generator.py        # IdentityGenerator - persons, IDs, cards, IP, assets
│   ├── synthworld.py       # SynthWorld - families, communities, graphs
│   ├── ml_predictor.py     # MLPredictor - origin-country prediction
│   ├── crypto.py           # CryptoManager - encryption + masking
│   └── exporter.py         # Exporter - JSON, CSV, SQLite, Excel, PDF
├── data/                   # state, models, logs (git-ignored)
├── exports/                # Exported files (git-ignored)
├── requirements.txt
├── pyproject.toml          # ruff config
└── .venv/                  # Virtual environment (git-ignored)
```
