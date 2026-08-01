# MinerTI

**Consola de Minería de Personas OSINT** - Un workbench en Python que genera **personas sintéticas** realistas para investigación OSINT, construcción de datasets y entrenamiento de investigación. Incluye una animación de arranque segura y un menú de consola en cajas.

> **Importante**: Cada persona es dato sintético generado aleatoriamente. Ninguna persona, dirección, teléfono o ID real corresponde a los valores generados. La herramienta está diseñada solo para investigación, educación y entornos de prueba controlados. No recopila ni almacena información personal real.

**Lee esta guía en inglés**: [README.md](README.md)

---

## Requisitos

- **Python 3.11+**
- Windows, macOS o Linux (ejemplos en PowerShell)
- Git (para clonar el repositorio)

## Descarga

### Clonar con Git

```powershell
git clone https://github.com/nonsec-py/MinerTI.git
cd MinerTI
```

### Descargar ZIP

1. Ve a https://github.com/nonsec-py/MinerTI
2. Haz clic en el botón verde **Code**
3. Selecciona **Download ZIP**
4. Extrae la carpeta y abre una terminal dentro de ella

## Instalación

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

En macOS/Linux activa con `source .venv/bin/activate`.

## Uso

### Consola interactiva

```powershell
.\.venv\Scripts\python.exe main.py
```

Al iniciar se reproduce una animación de arranque segura (lluvia de matriz + negociación de túnel). Luego aparece el menú principal en cajas con estas secciones:

- **Identity Intelligence** - mina una persona o un lote
- **Social Structure** - familias, comunidades y grafos de conexiones
- **Analysis & ML** - estadísticas del dataset y predicción de país de origen
- **Export** - JSON, CSV, SQLite, Excel, PDF e informes estadísticos
- **Security** - enmascarado, cifrado y descifrado
- **Data & State** - explorar, guardar, cargar y borrar datos

### Ejemplos programáticos

```powershell
.\.venv\Scripts\python.exe examples.py
```

### Como biblioteca

```python
from modules import IdentityGenerator

gen = IdentityGenerator()
person = gen.generate("ES")
print(person["personal"]["full_name"])
```

## Características

### IdentityGenerator (`modules/generator.py`)

Personas completas con:

- **15 países**: ES, CO, MX, AR, CL, PE, US, UK, FR, DE, IT, BR, JP, CN, IN
- **IDs nacionales válidos**: DNI-ES (mod 23), RUT-CL (mod 11), CPF-BR, ID Card-CN, Aadhaar-IN (Verhoeff), Codice Fiscale-IT
- **Tarjetas bancarias válidas por Luhn** (verificado 2000/2000)
- **Coherencia regional**: ciudad, región, código postal, dominio de correo, ISP, rango IP y marcas de vehículos coinciden con el país
- **Perfil rico**: datos físicos, ocupación, educación, estado civil, familia, huella digital (IPv4, IPv6, MAC, user agent) y activos (propiedades, vehículos)

### SynthWorld (`modules/synthworld.py`)

- **Familias**: apellido compartido, relaciones explícitas y edades coherentes
- **Comunidades**: varias familias interconectadas con vecinos acotados
- **Exportación de grafos** a JSON (nodos + aristas) o CSV (lista de aristas)

### MLPredictor (`modules/ml_predictor.py`)

- RandomForest con validación cruzada y persistencia joblib
- Entrenado con identidades de `IdentityGenerator` (coherencia train/predict)
- `predict_from_identity()` devuelve probabilidades reales y top-3

### CryptoManager (`modules/crypto.py`)

- Cifrado Fernet con derivación de clave PBKDF2-HMAC-SHA256
- Cifrado de cadenas y archivos, además de **enmascarado** completo de campos sensibles

### Exporter (`modules/exporter.py`)

- JSON, CSV, SQLite, Excel (openpyxl) y PDF (fpdf2) con imports perezosos
- `generate_report()` agrega estadísticas (países, regiones, géneros, tarjetas)

## Datos y estado

Los archivos de ejecución se guardan en `data/`:

- `state.json` - identidades, familias y comunidades guardadas
- `models/` - modelo ML persistido (joblib)
- `logs/` - logs rotativos
- `data/.enc_key` - clave de cifrado local (auto-generada, nunca se sube)

Los archivos exportados van a `exports/`.

## Seguridad

- **Sin secretos hardcodeados**: la clave de cifrado proviene de la variable de entorno `ENCRYPTION_KEY`. Si no está definida, se genera una clave aleatoria una vez y se guarda en `data/.enc_key` (ignorada por git) para que los archivos cifrados sigan siendo descifrables.
- Los datos sensibles se **enmascaran** antes de exportar.
- **Cifrado autenticado** (Fernet/AES) para datos en reposo.
- **Solo datos sintéticos**: no se almacena información personal real.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe examples.py
.\.venv\Scripts\python.exe main.py
```

## Estructura del proyecto

```
MinerTI/
├── main.py                 # Consola interactiva (punto de entrada)
├── examples.py             # Ejemplos de uso programático
├── config.py               # Constantes, dataset de países, directorios, logging
├── modules/
│   ├── __init__.py         # Re-exporta las clases públicas
│   ├── boot.py             # Animación de arranque de túnel seguro
│   ├── generator.py        # IdentityGenerator - personas, IDs, tarjetas, IP, activos
│   ├── synthworld.py       # SynthWorld - familias, comunidades, grafos
│   ├── ml_predictor.py     # MLPredictor - predicción de país de origen
│   ├── crypto.py           # CryptoManager - cifrado + enmascarado
│   └── exporter.py         # Exporter - JSON, CSV, SQLite, Excel, PDF
├── data/                   # estado, modelos, logs (ignorado por git)
├── exports/                # archivos exportados (ignorado por git)
├── requirements.txt
├── pyproject.toml          # configuración de ruff
└── .venv/                  # entorno virtual (ignorado por git)
```
