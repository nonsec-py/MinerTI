"""Central configuration for the OSINT Persona Research Console.

Holds directories, limits, the country dataset, encryption, ML and
logging settings. Imported once by every module.
"""

from __future__ import annotations

import logging
import os
import secrets
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Final

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # python-dotenv is optional
    pass

# ---------------------------------------------------------------------------
# Application info
# ---------------------------------------------------------------------------
APP_NAME: Final[str] = "MINERTI"
APP_SUBTITLE: Final[str] = "SECURE MINING & RECON TERMINAL"
VERSION: Final[str] = "4.0.0"

# ---------------------------------------------------------------------------
# Directories (created automatically)
# ---------------------------------------------------------------------------
BASE_DIR: Final[Path] = Path(__file__).resolve().parent
DATA_DIR: Final[Path] = BASE_DIR / "data"
EXPORT_DIR: Final[Path] = BASE_DIR / "exports"
LOG_DIR: Final[Path] = DATA_DIR / "logs"
MODEL_DIR: Final[Path] = DATA_DIR / "models"

for _dir in (DATA_DIR, EXPORT_DIR, LOG_DIR, MODEL_DIR):
    _dir.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Generation limits
# ---------------------------------------------------------------------------
MAX_IDENTITIES: Final[int] = 10000
MAX_WORLDS: Final[int] = 1000
MAX_BATCH: Final[int] = 1000
DEFAULT_BATCH: Final[int] = 10

# ---------------------------------------------------------------------------
# Country dataset (single source of truth for identity generation)
# ---------------------------------------------------------------------------
# Each country carries:
#   phone_prefix / phone : national dialing + (allowed first digits, length)
#   id_type               : national identifier name
#   cities / regions      : parallel lists (index-aligned city <-> state/region)
#   postal_codes          : parallel to cities (index-aligned)
#   ip_ranges             : plausible public IPv4 prefixes (first two octets)
#   isps                  : common providers
#   currency              : (ISO code, symbol)
#   vehicle_brands        : common local brands
#   email_domains         : plausible local email providers
COUNTRIES: Final[dict[str, dict[str, object]]] = {
    "ES": {
        "name": "Spain",
        "phone_prefix": "+34",
        "phone": ("6789", 9),
        "id_type": "DNI",
        "cities": ["Madrid", "Barcelona", "Valencia", "Sevilla", "Zaragoza",
                   "Málaga", "Murcia", "Palma", "Bilbao", "Alicante"],
        "regions": ["Community of Madrid", "Catalonia", "Valencian Community",
                    "Andalusia", "Aragon", "Andalusia", "Region of Murcia",
                    "Balearic Islands", "Basque Country", "Valencian Community"],
        "streets": ["Calle Mayor", "Gran Vía", "Calle Alcalá",
                    "Paseo de la Castellana", "Calle Diagonal", "Calle Serrano"],
        "postal_codes": ["28001", "08001", "46001", "41001", "50001",
                         "29001", "30001", "07001", "48001", "03001"],
        "ip_ranges": ["80.24", "83.51", "84.120", "88.0", "212.14",
                      "213.96", "217.124", "195.57"],
        "isps": ["Movistar", "Vodafone", "Orange", "MásMóvil", "Euskaltel"],
        "currency": ("EUR", "€"),
        "vehicle_brands": ["SEAT", "Renault", "Peugeot", "Citroën", "Toyota",
                           "Volkswagen", "Kia", "Dacia"],
        "email_domains": ["gmail.com", "outlook.es", "yahoo.es", "hotmail.es",
                          "telefonica.net"],
    },
    "CO": {
        "name": "Colombia",
        "phone_prefix": "+57",
        "phone": ("3", 10),
        "id_type": "Cédula de Ciudadanía",
        "cities": ["Bogotá", "Medellín", "Cali", "Barranquilla", "Cartagena",
                   "Cúcuta", "Bucaramanga", "Pereira", "Santa Marta", "Ibagué"],
        "regions": ["Bogotá D.C.", "Antioquia", "Valle del Cauca", "Atlántico",
                    "Bolívar", "Norte de Santander", "Santander", "Risaralda",
                    "Magdalena", "Tolima"],
        "streets": ["Carrera 7", "Calle 72", "Avenida El Dorado", "Carrera 15",
                    "Calle 100", "Avenida 68"],
        "postal_codes": ["110111", "050001", "760001", "080001", "130001",
                         "540001", "680001", "660001", "470001", "730001"],
        "ip_ranges": ["186.80", "190.0", "190.12", "191.95", "200.24",
                      "181.49", "179.1"],
        "isps": ["Claro", "Movistar", "Tigo", "ETB", "Avantel"],
        "currency": ("COP", "$"),
        "vehicle_brands": ["Renault", "Chevrolet", "Toyota", "Mazda", "Kia",
                           "Hyundai", "Suzuki", "Nissan"],
        "email_domains": ["gmail.com", "outlook.com", "hotmail.com",
                          "yahoo.com", "tuta.io"],
    },
    "MX": {
        "name": "Mexico",
        "phone_prefix": "+52",
        "phone": ("123", 10),
        "id_type": "RFC",
        "cities": ["Ciudad de México", "Guadalajara", "Monterrey", "Puebla",
                   "Tijuana", "León", "Querétaro", "Mérida",
                   "San Luis Potosí", "Aguascalientes"],
        "regions": ["Mexico City", "Jalisco", "Nuevo León", "Puebla",
                    "Baja California", "Guanajuato", "Querétaro", "Yucatán",
                    "San Luis Potosí", "Aguascalientes"],
        "streets": ["Avenida Insurgentes", "Paseo de la Reforma", "Calle Madero",
                    "Avenida Juárez", "Avenida Revolución"],
        "postal_codes": ["01000", "44100", "64000", "72000", "22000",
                         "37000", "76000", "97000", "78000", "20000"],
        "ip_ranges": ["187.190", "189.143", "201.110", "200.56", "189.160",
                      "148.213", "2806:10b"],
        "isps": ["Telmex", "Izzi", "Megacable", "Totalplay", "AT&T México"],
        "currency": ("MXN", "$"),
        "vehicle_brands": ["Chevrolet", "Nissan", "Volkswagen", "Toyota",
                           "Honda", "Kia", "Mazda", "Ford"],
        "email_domains": ["gmail.com", "outlook.com", "hotmail.com",
                          "yahoo.com.mx", "prodigy.net.mx"],
    },
    "AR": {
        "name": "Argentina",
        "phone_prefix": "+54",
        "phone": ("11", 10),
        "id_type": "DNI",
        "cities": ["Buenos Aires", "Córdoba", "Rosario", "Mendoza", "La Plata",
                   "Tucumán", "Mar del Plata", "Salta", "Santa Fe", "San Juan"],
        "regions": ["Buenos Aires", "Córdoba", "Santa Fe", "Mendoza",
                    "Buenos Aires", "Tucumán", "Buenos Aires", "Salta",
                    "Santa Fe", "San Juan"],
        "streets": ["Avenida Corrientes", "Calle Florida", "Avenida 9 de Julio",
                    "Calle Lavalle", "Avenida Santa Fe"],
        "postal_codes": ["1000", "5000", "2000", "5500", "1900",
                         "4000", "7600", "4400", "3000", "5400"],
        "ip_ranges": ["200.42", "186.18", "190.16", "201.213", "181.164",
                      "186.58", "200.115"],
        "isps": ["Telecentro", "Fibertel", "Movistar", "Personal", "Telecom"],
        "currency": ("ARS", "$"),
        "vehicle_brands": ["Chevrolet", "Ford", "Volkswagen", "Toyota",
                           "Renault", "Peugeot", "Fiat", "Citroën"],
        "email_domains": ["gmail.com", "outlook.com", "hotmail.com",
                          "yahoo.com.ar", "fibertel.com.ar"],
    },
    "CL": {
        "name": "Chile",
        "phone_prefix": "+56",
        "phone": ("9", 9),
        "id_type": "RUT",
        "cities": ["Santiago", "Valparaíso", "Concepción", "La Serena",
                   "Antofagasta", "Rancagua", "Temuco", "Iquique",
                   "Puerto Montt", "Copiapó"],
        "regions": ["Metropolitana", "Valparaíso", "Biobío", "Coquimbo",
                    "Antofagasta", "O'Higgins", "Araucanía", "Tarapacá",
                    "Los Lagos", "Atacama"],
        "streets": ["Avenida Providencia", "Calle Huérfanos",
                    "Avenida Libertador Bernardo O'Higgins", "Calle Mac Iver",
                    "Avenida Pedro de Valdivia"],
        "postal_codes": ["8320000", "2340000", "4030000", "1700000", "1240000",
                         "2820000", "4780000", "1100000", "5480000", "1530000"],
        "ip_ranges": ["200.27", "190.160", "201.215", "186.79", "152.231",
                      "191.112", "181.30"],
        "isps": ["Movistar", "Claro", "Entel", "VTR", "Mundo Pacífico"],
        "currency": ("CLP", "$"),
        "vehicle_brands": ["Chevrolet", "Toyota", "Suzuki", "Kia", "Hyundai",
                           "Peugeot", "Mitsubishi", "Nissan"],
        "email_domains": ["gmail.com", "outlook.com", "hotmail.com",
                          "yahoo.com", "entelchile.net"],
    },
    "PE": {
        "name": "Peru",
        "phone_prefix": "+51",
        "phone": ("9", 9),
        "id_type": "DNI",
        "cities": ["Lima", "Arequipa", "Cusco", "Trujillo", "Chiclayo",
                   "Piura", "Iquitos", "Huancayo", "Tacna", "Pucallpa"],
        "regions": ["Lima", "Arequipa", "Cusco", "La Libertad", "Lambayeque",
                    "Piura", "Loreto", "Junín", "Tacna", "Ucayali"],
        "streets": ["Avenida Larco", "Jirón de la Unión", "Avenida Arequipa",
                    "Calle Palacio", "Avenida Grau"],
        "postal_codes": ["15001", "04001", "08001", "13001", "14001",
                         "20001", "16001", "12001", "23001", "25001"],
        "ip_ranges": ["200.60", "190.116", "181.64", "200.37", "190.12",
                      "186.95", "216.244"],
        "isps": ["Movistar", "Claro", "Bitel", "Entel", "Fibertel Perú"],
        "currency": ("PEN", "S/"),
        "vehicle_brands": ["Toyota", "Hyundai", "Kia", "Chevrolet", "Nissan",
                           "Mitsubishi", "Suzuki", "Renault"],
        "email_domains": ["gmail.com", "outlook.com", "hotmail.com",
                          "yahoo.com", "claro.com.pe"],
    },
    "US": {
        "name": "United States",
        "phone_prefix": "+1",
        "phone": ("2345678", 10),
        "id_type": "SSN",
        "cities": ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix",
                   "Philadelphia", "San Antonio", "San Diego", "Dallas", "Miami"],
        "regions": ["New York", "California", "Illinois", "Texas", "Arizona",
                    "Pennsylvania", "Texas", "California", "Texas", "Florida"],
        "streets": ["Main Street", "Broadway", "5th Avenue",
                    "Pennsylvania Avenue", "Sunset Boulevard", "Wall Street"],
        "postal_codes": ["10001", "90001", "60601", "77001", "85001",
                         "19101", "78201", "92101", "75201", "33101"],
        "ip_ranges": ["24.123", "66.249", "68.163", "71.108", "73.8",
                      "96.20", "98.108", "100.37"],
        "isps": ["Comcast", "AT&T", "Verizon", "Spectrum", "Cox", "CenturyLink"],
        "currency": ("USD", "$"),
        "vehicle_brands": ["Ford", "Chevrolet", "Toyota", "Honda", "Jeep",
                           "Dodge", "BMW", "Tesla"],
        "email_domains": ["gmail.com", "outlook.com", "yahoo.com", "aol.com",
                          "hotmail.com", "icloud.com"],
    },
    "UK": {
        "name": "United Kingdom",
        "phone_prefix": "+44",
        "phone": ("7", 10),
        "id_type": "NI Number",
        "cities": ["London", "Manchester", "Birmingham", "Liverpool", "Leeds",
                   "Glasgow", "Edinburgh", "Bristol", "Cardiff", "Belfast"],
        "regions": ["England", "England", "England", "England", "England",
                    "Scotland", "Scotland", "England", "Wales", "Northern Ireland"],
        "streets": ["Oxford Street", "Baker Street", "Downing Street",
                    "Abbey Road", "King's Road"],
        "postal_codes": ["SW1A 1AA", "M1 1AE", "B1 1HQ", "L1 8JQ", "LS1 1UR",
                         "G1 1XW", "EH1 1QS", "BS1 4DJ", "CF10 1EP", "BT1 1AA"],
        "ip_ranges": ["82.132", "86.27", "90.192", "92.40", "94.13",
                      "81.129", "88.109"],
        "isps": ["BT", "Sky", "Virgin Media", "TalkTalk", "EE", "Vodafone UK"],
        "currency": ("GBP", "£"),
        "vehicle_brands": ["Ford", "Vauxhall", "Volkswagen", "BMW", "Audi",
                           "Toyota", "Mercedes-Benz", "Nissan"],
        "email_domains": ["gmail.com", "outlook.com", "hotmail.co.uk",
                          "yahoo.co.uk", "icloud.com"],
    },
    "FR": {
        "name": "France",
        "phone_prefix": "+33",
        "phone": ("67", 9),
        "id_type": "NIR",
        "cities": ["Paris", "Marseille", "Lyon", "Toulouse", "Nice",
                   "Nantes", "Strasbourg", "Bordeaux", "Lille", "Montpellier"],
        "regions": ["Île-de-France", "Provence-Alpes-Côte d'Azur",
                    "Auvergne-Rhône-Alpes", "Occitanie", "Provence-Alpes-Côte d'Azur",
                    "Pays de la Loire", "Grand Est", "Nouvelle-Aquitaine",
                    "Hauts-de-France", "Occitanie"],
        "streets": ["Rue de Rivoli", "Champs-Élysées", "Boulevard Saint-Germain",
                    "Rue du Faubourg Saint-Honoré"],
        "postal_codes": ["75001", "13001", "69001", "31000", "06000",
                         "44000", "67000", "33000", "59000", "34000"],
        "ip_ranges": ["82.64", "83.113", "86.192", "88.161", "92.184",
                      "93.13", "109.217"],
        "isps": ["Orange", "SFR", "Bouygues Telecom", "Free", "Sosh"],
        "currency": ("EUR", "€"),
        "vehicle_brands": ["Peugeot", "Renault", "Citroën", "Dacia",
                           "Volkswagen", "Toyota", "BMW", "Fiat"],
        "email_domains": ["gmail.com", "outlook.fr", "orange.fr", "sfr.fr",
                          "free.fr", "laposte.net"],
    },
    "DE": {
        "name": "Germany",
        "phone_prefix": "+49",
        "phone": ("15", 11),
        "id_type": "Steuer ID",
        "cities": ["Berlin", "Hamburg", "Munich", "Cologne", "Frankfurt",
                   "Stuttgart", "Düsseldorf", "Leipzig", "Dortmund", "Essen"],
        "regions": ["Berlin", "Hamburg", "Bavaria", "North Rhine-Westphalia",
                    "Hesse", "Baden-Württemberg", "North Rhine-Westphalia",
                    "Saxony", "North Rhine-Westphalia", "North Rhine-Westphalia"],
        "streets": ["Unter den Linden", "Friedrichstraße", "Kurfürstendamm",
                    "Bahnhofstraße", "Marienplatz"],
        "postal_codes": ["10115", "20095", "80331", "50667", "60311",
                         "70173", "40210", "04109", "44135", "45127"],
        "ip_ranges": ["79.214", "80.129", "84.152", "87.188", "88.130",
                      "91.42", "92.192"],
        "isps": ["Deutsche Telekom", "Vodafone", "O2", "1&1", "Telefónica"],
        "currency": ("EUR", "€"),
        "vehicle_brands": ["Volkswagen", "BMW", "Mercedes-Benz", "Audi",
                           "Opel", "Ford", "Toyota", "Skoda"],
        "email_domains": ["gmail.com", "web.de", "gmx.de", "t-online.de",
                          "outlook.de", "freenet.de"],
    },
    "IT": {
        "name": "Italy",
        "phone_prefix": "+39",
        "phone": ("3", 10),
        "id_type": "Codice Fiscale",
        "cities": ["Rome", "Milan", "Naples", "Turin", "Palermo", "Genoa",
                   "Bologna", "Florence", "Bari", "Venice"],
        "regions": ["Lazio", "Lombardy", "Campania", "Piedmont", "Sicily",
                    "Liguria", "Emilia-Romagna", "Tuscany", "Apulia", "Veneto"],
        "streets": ["Via dei Fori Imperiali", "Via del Corso", "Via Veneto",
                    "Via Garibaldi", "Via Roma"],
        "postal_codes": ["00184", "20121", "80100", "10121", "90133",
                         "16121", "40121", "50122", "70121", "30100"],
        "ip_ranges": ["79.41", "87.9", "88.147", "93.44", "95.232",
                      "151.60", "176.201"],
        "isps": ["TIM", "Vodafone Italia", "Wind Tre", "Fastweb", "Iliad"],
        "currency": ("EUR", "€"),
        "vehicle_brands": ["Fiat", "Lancia", "Alfa Romeo", "Volkswagen",
                           "Renault", "Toyota", "Dacia", "BMW"],
        "email_domains": ["gmail.com", "libero.it", "virgilio.it", "tim.it",
                          "outlook.it", "yahoo.it"],
    },
    "BR": {
        "name": "Brazil",
        "phone_prefix": "+55",
        "phone": ("11", 11),
        "id_type": "CPF",
        "cities": ["São Paulo", "Rio de Janeiro", "Brasília", "Salvador",
                   "Fortaleza", "Belo Horizonte", "Manaus", "Curitiba",
                   "Recife", "Porto Alegre"],
        "regions": ["São Paulo", "Rio de Janeiro", "Federal District", "Bahia",
                    "Ceará", "Minas Gerais", "Amazonas", "Paraná",
                    "Pernambuco", "Rio Grande do Sul"],
        "streets": ["Avenida Paulista", "Copacabana", "Avenida Atlântica",
                    "Rua Augusta", "Avenida Brasil"],
        "postal_codes": ["01310", "22070", "70040", "40000", "60000",
                         "30130", "69000", "80010", "50000", "90010"],
        "ip_ranges": ["177.100", "179.180", "187.108", "189.90", "191.32",
                      "200.145", "177.205"],
        "isps": ["Vivo", "Claro", "Oi", "TIM", "NET Virtua"],
        "currency": ("BRL", "R$"),
        "vehicle_brands": ["Fiat", "Chevrolet", "Volkswagen", "Toyota",
                           "Hyundai", "Honda", "Jeep", "Renault"],
        "email_domains": ["gmail.com", "outlook.com", "hotmail.com",
                          "yahoo.com.br", "uol.com.br"],
    },
    "JP": {
        "name": "Japan",
        "phone_prefix": "+81",
        "phone": ("9", 10),
        "id_type": "My Number",
        "cities": ["Tokyo", "Osaka", "Kyoto", "Nagoya", "Sapporo", "Fukuoka",
                   "Kobe", "Yokohama", "Kawasaki", "Hiroshima"],
        "regions": ["Tokyo", "Osaka", "Kyoto", "Aichi", "Hokkaido", "Fukuoka",
                    "Hyogo", "Kanagawa", "Kanagawa", "Hiroshima"],
        "streets": ["Shibuya Crossing", "Ginza Street", "Omotesando",
                    "Dotonbori", "Roppongi"],
        "postal_codes": ["100-0001", "530-0001", "600-0001", "460-0001",
                         "060-0001", "810-0001", "650-0001", "220-0001",
                         "210-0001", "730-0001"],
        "ip_ranges": ["126.112", "133.175", "153.190", "202.240", "210.168",
                      "218.46", "220.220"],
        "isps": ["NTT", "SoftBank", "KDDI au", "Rakuten Mobile", "IIJ"],
        "currency": ("JPY", "¥"),
        "vehicle_brands": ["Toyota", "Honda", "Nissan", "Mazda", "Suzuki",
                           "Subaru", "Mitsubishi", "Lexus"],
        "email_domains": ["gmail.com", "yahoo.co.jp", "docomo.ne.jp",
                          "ezweb.ne.jp", "softbank.ne.jp"],
    },
    "CN": {
        "name": "China",
        "phone_prefix": "+86",
        "phone": ("13", 11),
        "id_type": "ID Card",
        "cities": ["Beijing", "Shanghai", "Guangzhou", "Shenzhen", "Chengdu",
                   "Hangzhou", "Wuhan", "Xi'an", "Nanjing", "Chongqing"],
        "regions": ["Beijing", "Shanghai", "Guangdong", "Guangdong", "Sichuan",
                    "Zhejiang", "Hubei", "Shaanxi", "Jiangsu", "Chongqing"],
        "streets": ["Wangfujing Street", "Nanjing Road", "Renmin Avenue",
                    "Changan Avenue", "Middle Huaihai Road"],
        "postal_codes": ["100000", "200000", "510000", "518000", "610000",
                         "310000", "430000", "710000", "210000", "400000"],
        "ip_ranges": ["101.227", "114.80", "116.48", "120.192", "139.226",
                      "183.240", "220.170"],
        "isps": ["China Telecom", "China Unicom", "China Mobile"],
        "currency": ("CNY", "¥"),
        "vehicle_brands": ["BYD", "Geely", "Chery", "Changan", "Haval", "MG",
                           "GAC", "Wuling"],
        "email_domains": ["qq.com", "163.com", "126.com", "sina.com",
                          "gmail.com", "sohu.com"],
    },
    "IN": {
        "name": "India",
        "phone_prefix": "+91",
        "phone": ("6789", 10),
        "id_type": "Aadhaar",
        "cities": ["Mumbai", "Delhi", "Bangalore", "Hyderabad", "Chennai",
                   "Kolkata", "Pune", "Ahmedabad", "Jaipur", "Surat"],
        "regions": ["Maharashtra", "Delhi", "Karnataka", "Telangana",
                    "Tamil Nadu", "West Bengal", "Maharashtra", "Gujarat",
                    "Rajasthan", "Gujarat"],
        "streets": ["MG Road", "Bandra West", "Connaught Place",
                    "Juhu Tara Road", "Church Street"],
        "postal_codes": ["400001", "110001", "560001", "500001", "600001",
                         "700001", "411001", "380001", "302001", "395001"],
        "ip_ranges": ["103.37", "106.51", "110.227", "117.203", "122.166",
                      "202.142", "203.192"],
        "isps": ["Jio", "Airtel", "BSNL", "Vi", "ACT Fibernet"],
        "currency": ("INR", "₹"),
        "vehicle_brands": ["Maruti Suzuki", "Hyundai", "Tata", "Mahindra",
                           "Honda", "Toyota", "Kia", "Renault"],
        "email_domains": ["gmail.com", "outlook.com", "rediffmail.com",
                          "yahoo.in", "hotmail.com"],
    },
}

# ---------------------------------------------------------------------------
# Encryption
# ---------------------------------------------------------------------------
# The passphrase comes from the ENCRYPTION_KEY environment variable. When it
# is not set, a random key is generated once and stored in data/.enc_key so
# encrypted artifacts stay decryptable across sessions without shipping any
# secret in the repository.
def _load_encryption_key() -> str:
    env_key = os.getenv("ENCRYPTION_KEY")
    if env_key:
        return env_key
    key_file = DATA_DIR / ".enc_key"
    if key_file.exists():
        return key_file.read_text(encoding="utf-8").strip()
    key = secrets.token_urlsafe(32)
    key_file.write_text(key, encoding="utf-8")
    logging.getLogger(__name__).warning(
        "ENCRYPTION_KEY not set; generated local key in %s", key_file)
    return key


ENCRYPTION_KEY: Final[str] = _load_encryption_key()
ENCRYPTION_SALT: Final[bytes] = b"identity_panel_salt"

# ---------------------------------------------------------------------------
# Boot sequence (cosmetic hacker console intro)
# ---------------------------------------------------------------------------
BOOT_ANIMATION_ENABLED: Final[bool] = True
BOOT_SPEED: Final[float] = 1.0  # multiplier applied to every boot delay
BOOT_MATRIX_SECONDS: Final[float] = 2.0

# ---------------------------------------------------------------------------
# Main menu
# ---------------------------------------------------------------------------
MENU_COLUMN_GAP: Final[int] = 2
MENU_MAX_WIDTH: Final[int] = 110

# ---------------------------------------------------------------------------
# Machine Learning
# ---------------------------------------------------------------------------
ML_MODEL_PATH: Final[Path] = MODEL_DIR
TRAIN_DATA_PATH: Final[Path] = DATA_DIR / "train_data.csv"
ML_RANDOM_STATE: Final[int] = 42
ML_DEFAULT_SAMPLES: Final[int] = 1000
ML_CV_FOLDS: Final[int] = 5

# ---------------------------------------------------------------------------
# Logging (rotating, 1 MB x 3 copies)
# ---------------------------------------------------------------------------
LOG_LEVEL: Final[int] = logging.INFO
LOG_FORMAT: Final[str] = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"

_LOG_FILE: Final[Path] = LOG_DIR / "identity_panel.log"
_handler = RotatingFileHandler(_LOG_FILE, maxBytes=1_000_000, backupCount=3,
                               encoding="utf-8")
_handler.setFormatter(logging.Formatter(LOG_FORMAT))

root_logger = logging.getLogger()
root_logger.setLevel(LOG_LEVEL)
if not root_logger.handlers:  # avoid duplicate handlers on reload
    root_logger.addHandler(_handler)

# ---------------------------------------------------------------------------
# Public helpers
# ---------------------------------------------------------------------------
VALID_COUNTRY_CODES: Final[list[str]] = list(COUNTRIES.keys())


def country_exists(code: str) -> bool:
    """Return ``True`` if the country code is supported."""
    return code in COUNTRIES
