"""Generador de identidades sintéticas.

Unifica la generación de nombres, IDs nacionales, emails, teléfonos,
direcciones, tarjetas (Luhn) y credenciales de acceso en una única clase
con type hints y datos por región.

PROPÓSITO: exclusivamente pruebas académicas y educativas en entorno
controlado. TODOS los datos generados son ficticios.

Uso básico::

    from modules.generator import IdentityGenerator

    gen = IdentityGenerator()
    identidad = gen.generate("ES")
    lote = gen.generate_batch(count=50, country="CO")
"""

from __future__ import annotations

import logging
import random
import secrets
import string
import unicodedata
from collections.abc import Callable
from datetime import datetime
from typing import Any

from config import COUNTRIES, VERSION

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Datos de nombres por región (para realismo multi-país)
# ---------------------------------------------------------------------------
# Un país se asocia a una región idiomática; cada región tiene nombres
# masculinos, femeninos y apellidos propios.
_REGIONS: dict[str, str] = {
    "ES": "spanish", "CO": "spanish", "MX": "spanish", "AR": "spanish",
    "CL": "spanish", "PE": "spanish",
    "US": "english", "UK": "english",
    "FR": "french",
    "DE": "german",
    "IT": "italian",
    "BR": "portuguese",
    "JP": "japanese",
    "CN": "chinese",
    "IN": "indian",
}

_NAME_DATA: dict[str, dict[str, list[str]]] = {
    "spanish": {
        "male": ["Juan", "Carlos", "David", "José", "Francisco", "Antonio",
                 "Javier", "Manuel", "Luis", "Miguel", "Pedro", "Pablo",
                 "Jorge", "Diego", "Alejandro", "Sergio", "Daniel", "Adrián",
                 "Raúl", "Óscar", "Fernando", "Hugo", "Lucas", "Mateo"],
        "female": ["María", "Ana", "Laura", "Sofía", "Carmen", "Isabel",
                   "Lucía", "Elena", "Pilar", "Rosa", "Julia", "Natalia",
                   "Silvia", "Marta", "Cristina", "Paula", "Sara", "Clara",
                   "Valeria", "Martina", "Alicia", "Teresa", "Beatriz", "Eva"],
        "last": ["García", "Rodríguez", "Martínez", "López", "González",
                 "Pérez", "Sánchez", "Ramírez", "Torres", "Flores", "Rivera",
                 "Morales", "Ortiz", "Cruz", "Reyes", "Gutiérrez", "Mendoza",
                 "Herrera", "Rojas", "Vargas", "Jiménez", "Castro", "Silva",
                 "Moreno", "Romero", "Álvarez", "Ruiz", "Díaz", "Gómez"],
    },
    "english": {
        "male": ["James", "John", "Robert", "Michael", "William", "David",
                 "Richard", "Joseph", "Thomas", "Charles", "Christopher",
                 "Daniel", "Matthew", "Anthony", "Mark", "Donald", "Steven",
                 "Paul", "Andrew", "Joshua"],
        "female": ["Mary", "Patricia", "Jennifer", "Linda", "Elizabeth",
                   "Barbara", "Susan", "Jessica", "Sarah", "Karen", "Lisa",
                   "Nancy", "Betty", "Margaret", "Sandra", "Ashley", "Kimberly",
                   "Emily", "Donna", "Michelle"],
        "last": ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia",
                 "Miller", "Davis", "Rodriguez", "Martinez", "Hernandez",
                 "Lopez", "Wilson", "Anderson", "Thomas", "Taylor", "Moore",
                 "Jackson", "Martin", "Lee", "Perez", "Thompson", "White"],
    },
    "french": {
        "male": ["Lucas", "Louis", "Gabriel", "Arthur", "Jules", "Adam",
                 "Hugo", "Léo", "Paul", "Nathan", "Tom", "Marcel", "Émile",
                 "Antoine", "Victor"],
        "female": ["Emma", "Camille", "Louise", "Léa", "Chloé", "Manon",
                   "Jade", "Lola", "Sarah", "Inès", "Amélie", "Nathalie",
                   "Sophie", "Julie", "Claire"],
        "last": ["Martin", "Bernard", "Dubois", "Thomas", "Robert", "Richard",
                 "Petit", "Durand", "Leroy", "Moreau", "Simon", "Laurent",
                 "Lefebvre", "Michel", "Garcia", "Fournier"],
    },
    "german": {
        "male": ["Lukas", "Leon", "Finn", "Jonas", "Maximilian", "Paul",
                 "Felix", "Luca", "Elias", "Louis", "Emil", "Karl", "Otto",
                 "Friedrich", "Hans"],
        "female": ["Emma", "Mia", "Hannah", "Sophie", "Lena", "Anna", "Lea",
                   "Clara", "Marie", "Laura", "Greta", "Lotte", "Heidi",
                   "Ursula", "Ingrid"],
        "last": ["Müller", "Schmidt", "Schneider", "Fischer", "Weber",
                 "Meyer", "Wagner", "Becker", "Schulz", "Hoffmann", "Koch",
                 "Richter", "Klein", "Wolf", "Neumann"],
    },
    "italian": {
        "male": ["Francesco", "Alessandro", "Lorenzo", "Matteo", "Andrea",
                 "Leonardo", "Gabriele", "Riccardo", "Tommaso", "Giuseppe",
                 "Marco", "Antonio", "Giovanni", "Paolo", "Roberto"],
        "female": ["Sofia", "Giulia", "Aurora", "Alice", "Ginevra", "Emma",
                   "Giorgia", "Greta", "Beatrice", "Anna", "Maria", "Chiara",
                   "Francesca", "Elena", "Valentina"],
        "last": ["Rossi", "Russo", "Ferrari", "Esposito", "Bianchi", "Romano",
                 "Colombo", "Ricci", "Marino", "Greco", "Bruno", "Gallo",
                 "Conti", "De Luca", "Mancini"],
    },
    "portuguese": {
        "male": ["Miguel", "Arthur", "Davi", "Gabriel", "Bernardo", "Heitor",
                 "Lorenzo", "Théo", "Pedro", "João", "Lucas", "Matheus",
                 "Guilherme", "Rafael", "Felipe"],
        "female": ["Alice", "Sophia", "Helena", "Valentina", "Laura", "Isabella",
                   "Manuela", "Júlia", "Lívia", "Cecília", "Mariana", "Beatriz",
                   "Gabriela", "Camila", "Vitória"],
        "last": ["Silva", "Santos", "Oliveira", "Souza", "Rodrigues", "Ferreira",
                 "Alves", "Pereira", "Lima", "Gomes", "Costa", "Ribeiro",
                 "Carvalho", "Almeida", "Nascimento"],
    },
    "japanese": {
        "male": ["Hiroshi", "Kenji", "Takashi", "Yuki", "Haruto", "Sora",
                 "Ren", "Daiki", "Kaito", "Sota", "Taro", "Jiro", "Isamu",
                 "Kazuki", "Ryo"],
        "female": ["Sakura", "Yui", "Hana", "Aoi", "Yuna", "Rin", "Mio",
                   "Emi", "Akari", "Kaede", "Hikari", "Naoko", "Yoko",
                   "Keiko", "Aiko"],
        "last": ["Tanaka", "Suzuki", "Takahashi", "Watanabe", "Ito", "Yamamoto",
                 "Nakamura", "Kobayashi", "Kato", "Yoshida", "Yamada", "Sasaki",
                 "Yamaguchi", "Matsumoto", "Inoue"],
    },
    "chinese": {
        "male": ["Wei", "Jun", "Lei", "Peng", "Hao", "Ming", "Qiang", "Jian",
                 "Chao", "Yong", "Tao", "Bin", "Long", "Kai", "Gang"],
        "female": ["Mei", "Fang", "Li", "Xiu", "Yan", "Na", "Juan", "Ying",
                   "Hui", "Ping", "Xia", "Qing", "Ling", "Rui", "Jing"],
        "last": ["Wang", "Li", "Zhang", "Liu", "Chen", "Yang", "Huang", "Zhao",
                 "Wu", "Zhou", "Xu", "Sun", "Ma", "Zhu", "Hu", "Guo"],
    },
    "indian": {
        "male": ["Aarav", "Vihaan", "Arjun", "Rohan", "Aryan", "Aditya",
                 "Kabir", "Rahul", "Amit", "Vikram", "Ravi", "Sanjay",
                 "Kunal", "Nikhil", "Prashant"],
        "female": ["Aanya", "Diya", "Ananya", "Ishita", "Priya", "Anjali",
                   "Pooja", "Neha", "Kavya", "Sneha", "Ritu", "Divya",
                   "Meera", "Shreya", "Anita"],
        "last": ["Sharma", "Verma", "Gupta", "Kumar", "Singh", "Patel", "Shah",
                 "Reddy", "Nair", "Iyer", "Rao", "Mehta", "Joshi", "Chopra",
                 "Malhotra"],
    },
}

# ---------------------------------------------------------------------------
# Utilidades privadas
# ---------------------------------------------------------------------------
_DIGITS = string.digits


def _slugify(text: str) -> str:
    """Normaliza acentos/ñ y pasa a minúsculas (útil para emails/usuarios)."""
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = "".join(c for c in normalized if not unicodedata.combining(c))
    return ascii_text.lower().replace(" ", "").replace("ñ", "n")


def _random_digits(length: int) -> str:
    """Devuelve una cadena de ``length`` dígitos aleatorios."""
    return "".join(random.choices(_DIGITS, k=length))


# ---------------------------------------------------------------------------
# Algoritmos de verificación (IDs nacionales)
# ---------------------------------------------------------------------------
_DNI_LETTERS: str = "TRWAGMYFPDXBNJZSQVHLCKE"
_RUT_WEIGHTS: list[int] = [2, 3, 4, 5, 6, 7]
_CN_ID_WEIGHTS: list[int] = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
_CN_ID_CODES: str = "10X98765432"

# Tablas Verhoeff (Aadhaar)
_VERHOEFF_D: tuple = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9), (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
    (2, 3, 4, 0, 1, 7, 8, 9, 5, 6), (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
    (4, 0, 1, 2, 3, 9, 5, 6, 7, 8), (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
    (6, 5, 9, 8, 7, 1, 0, 4, 3, 2), (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
    (8, 7, 6, 5, 9, 3, 2, 1, 0, 4), (9, 8, 7, 6, 5, 4, 3, 2, 1, 0),
)
_VERHOEFF_P: tuple = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9), (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
    (5, 8, 0, 3, 7, 9, 6, 1, 4, 2), (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
    (9, 4, 5, 3, 1, 2, 6, 8, 7, 0), (4, 2, 8, 6, 5, 7, 3, 9, 0, 1),
    (2, 7, 9, 3, 8, 0, 6, 4, 1, 5), (7, 0, 4, 6, 9, 1, 3, 2, 5, 8),
)
_VERHOEFF_INV: tuple = (0, 4, 3, 2, 1, 5, 6, 7, 8, 9)

# Códigos de municipio italiano para el Codice Fiscale
_IT_CITY_CODES: dict[str, str] = {
    "Rome": "H501", "Milan": "F205", "Naples": "F839", "Turin": "L219",
    "Palermo": "G273", "Genoa": "D969", "Bologna": "A944",
    "Florence": "D612", "Bari": "A662", "Venice": "L736",
}
_IT_MONTHS: str = "ABCDEHLMPRST"


def _verhoeff_checksum(digits: str) -> int:
    """Calcula el dígito de control Verhoeff para una cadena de dígitos.

    El dígito de control ocupará la posición 0 del número completo, por
    lo que la primera cifra del cuerpo se procesa con el índice 1.
    """
    c = 0
    for i, ch in enumerate(reversed(digits)):
        c = _VERHOEFF_D[c][_VERHOEFF_P[(i + 1) % 8][int(ch)]]
    return _VERHOEFF_INV[c]


class IdentityGenerator:
    """Generador de identidades sintéticas ficticias.

    Atributos:
        countries: dataset completo de países (de ``config.COUNTRIES``).
    """

    def __init__(self) -> None:
        self.countries: dict[str, dict[str, Any]] = COUNTRIES
        # Registro de generadores de ID por código de país. Se resuelven
        # dinámicamente en ``generate_id``.
        self._id_generators: dict[str, Callable[[], str]] = {
            "ES": self._id_es_dni,
            "CO": self._id_co_cedula,
            "MX": self._id_mx_rfc,
            "AR": self._id_ar_dni,
            "CL": self._id_cl_rut,
            "PE": self._id_pe_dni,
            "US": self._id_us_ssn,
            "UK": self._id_uk_ni,
            "FR": self._id_fr_nir,
            "DE": self._id_de_steuer,
            "IT": self._id_it_codice_fiscale,
            "BR": self._id_br_cpf,
            "JP": self._id_jp_my_number,
            "CN": self._id_cn_card,
            "IN": self._id_in_aadhaar,
        }

    # ===================================================================
    # NOMBRES
    # ===================================================================
    def generate_name(
        self, gender: str | None = None, country_code: str = "ES"
    ) -> dict[str, str]:
        """Genera un nombre completo acorde a la región del país.

        Args:
            gender: ``'M'`` o ``'F'``; si es ``None`` se elige al azar.
            country_code: código ISO de país (para elegir la región).

        Returns:
            Diccionario con ``first``, ``last1``, ``last2``, ``full``
            y ``gender``.
        """
        if gender not in ("M", "F"):
            gender = random.choice(("M", "F"))
        region = _REGIONS.get(country_code, "spanish")
        pool = _NAME_DATA[region]
        first_pool = pool["male" if gender == "M" else "female"]

        first = random.choice(first_pool)
        last1 = random.choice(pool["last"])
        last2 = random.choice(pool["last"])
        while last2 == last1:
            last2 = random.choice(pool["last"])

        return {
            "first": first,
            "last1": last1,
            "last2": last2,
            "full": f"{first} {last1} {last2}",
            "full_short": f"{first} {last1}",
            "gender": gender,
        }

    # ===================================================================
    # IDENTIFICADORES NACIONALES (con dígito verificador cuando aplica)
    # ===================================================================
    def _id_es_dni(self) -> str:
        """NIF español: 8 dígitos + letra de control (módulo 23)."""
        number = random.randint(10000000, 99999999)
        return f"{number}{_DNI_LETTERS[number % 23]}"

    def _id_co_cedula(self) -> str:
        """Cédula colombiana: 8-10 dígitos."""
        return str(random.randint(1000000, 9999999999))

    def _id_mx_rfc(self) -> str:
        """RFC mexicano: 4 letras + YYMMDD + 3 caracteres homoclave."""
        region = _NAME_DATA["spanish"]
        last1 = random.choice(region["last"]).upper()
        last2 = random.choice(region["last"]).upper()
        first = random.choice(region["male"] + region["female"]).upper()
        # 2ª letra interna del primer apellido (vocal)
        vowel = random.choice("AEIOU")
        year = random.randint(1950, 2005)
        month = random.randint(1, 12)
        day = random.randint(1, 28)
        homoclave = "".join(
            random.choices(string.ascii_uppercase + _DIGITS, k=3)
        )
        return (f"{last1[0]}{vowel}{last2[0]}{first[0]}"
                f"{str(year)[-2:]}{month:02d}{day:02d}{homoclave}")

    def _id_ar_dni(self) -> str:
        """DNI argentino: 7-8 dígitos."""
        return str(random.randint(1000000, 99999999))

    def _id_cl_rut(self) -> str:
        """RUT chileno con dígito verificador real (módulo 11)."""
        body = str(random.randint(1000000, 29999999))
        total = sum(int(d) * _RUT_WEIGHTS[i % len(_RUT_WEIGHTS)]
                    for i, d in enumerate(reversed(body)))
        remainder = 11 - (total % 11)
        check = "0" if remainder == 11 else ("K" if remainder == 10
                                             else str(remainder))
        return f"{body}-{check}"

    def _id_pe_dni(self) -> str:
        """DNI peruano: 8 dígitos."""
        return str(random.randint(10000000, 99999999))

    def _id_us_ssn(self) -> str:
        """SSN estadounidense: formato 3-2-4 (áreas válidas)."""
        area = random.randint(100, 899)
        group = random.randint(1, 99)
        serial = random.randint(1, 9999)
        return f"{area:03d}-{group:02d}-{serial:04d}"

    def _id_uk_ni(self) -> str:
        """Número NI del Reino Unido: 2 letras + 6 dígitos + 1 letra."""
        valid_first = "ABCDEFGHJKLMPRSTWXYZ"
        valid_second = "ABCEGHJKLMNPRSTWXYZ"
        letters = random.choice(valid_first) + random.choice(valid_second)
        number = _random_digits(6)
        suffix = random.choice(valid_second)
        return f"{letters}{number}{suffix}"

    def _id_fr_nir(self) -> str:
        """NIR francés: 13 dígitos + clave de 2 dígitos (módulo 97)."""
        sex = random.choice("12")
        year = f"{random.randint(30, 99):02d}"
        month = f"{random.randint(1, 12):02d}"
        dept = f"{random.randint(1, 95):02d}"
        commune = _random_digits(3)
        order = _random_digits(3)
        base = f"{sex}{year}{month}{dept}{commune}{order}"
        key = 97 - (int(base) % 97)
        return f"{base}{key:02d}"

    def _id_de_steuer(self) -> str:
        """Steuer-ID alemán: 11 dígitos."""
        return _random_digits(11)

    def _id_it_codice_fiscale(self) -> str:
        """Codice Fiscale italiano (algoritmo real, checksum de 1 carácter)."""
        # 1) Apellido: consonantes (hasta 3) + vocales + padding 'X'
        surname = random.choice(_NAME_DATA["italian"]["last"])
        # 2) Nombre: si hay >= 4 consonantes usa la 1ª, 3ª y 4ª
        given = random.choice(
            _NAME_DATA["italian"]["male"] + _NAME_DATA["italian"]["female"]
        )

        def _code_part(text: str, name: bool) -> str:
            letters = [c for c in text if c.isalpha()]
            consonants = "".join(c.upper() for c in letters
                                 if c.upper() not in "AEIOU")
            vowels = "".join(c.upper() for c in letters
                             if c.upper() in "AEIOU")
            if not name:
                return (consonants + vowels + "XXX")[:3]
            if len(consonants) >= 4:
                chosen = consonants[0] + consonants[2] + consonants[3]
            else:
                chosen = consonants
            return (chosen + vowels + "XXX")[:3]

        code = _code_part(surname, False) + _code_part(given, True)

        year = random.randint(1945, 2005)
        month = random.randint(1, 12)
        day = random.randint(1, 28)
        gender = random.choice("MF")
        if gender == "F":
            day += 40

        code += f"{str(year)[-2:]}{_IT_MONTHS[month - 1]}{day:02d}"
        city = random.choice(list(_IT_CITY_CODES))
        code += _IT_CITY_CODES[city]

        # 3) Checksum: paridad de posición sobre el código de 15 caracteres
        def _value(ch: str) -> int:
            if ch.isdigit():
                return int(ch)
            return ord(ch) - ord("A") + 10

        total = 0
        for i, ch in enumerate(code):
            v = _value(ch)
            if i % 2 == 0:  # posiciones impares (1-based) -> pares 0-based
                total += v
            else:
                total += sum(int(d) for d in str(v * 2))
        check = chr((total % 26) + ord("A"))
        return code + check

    def _id_br_cpf(self) -> str:
        """CPF brasileño con los 2 dígitos verificadores reales."""
        base = _random_digits(9)
        # 1er verificador
        d1 = sum(int(base[i]) * (10 - i) for i in range(9)) % 11
        d1 = 0 if d1 < 2 else 11 - d1
        # 2º verificador
        d2 = sum(int(base[i]) * (11 - i) for i in range(9)) + d1 * 2
        d2 = d2 % 11
        d2 = 0 if d2 < 2 else 11 - d2
        return f"{base}{d1}{d2}"

    def _id_jp_my_number(self) -> str:
        """My Number japonés: 12 dígitos."""
        return _random_digits(12)

    def _id_cn_card(self) -> str:
        """ID card china de 18 dígitos con checksum real."""
        region = random.choice(["110101", "310101", "440101", "500101",
                                "610101", "330101", "510101", "320101"])
        year = random.randint(1950, 2005)
        month = random.randint(1, 12)
        day = random.randint(1, 28)
        body = f"{region}{year:04d}{month:02d}{day:02d}{random.randint(100, 999)}"
        total = sum(int(body[i]) * _CN_ID_WEIGHTS[i] for i in range(17))
        check = _CN_ID_CODES[total % 11]
        return body + check

    def _id_in_aadhaar(self) -> str:
        """Aadhaar indio: 12 dígitos con dígito Verhoeff."""
        body = _random_digits(11)
        return body + str(_verhoeff_checksum(body))

    def generate_id(self, country_code: str) -> dict[str, str]:
        """Genera el identificador nacional correspondiente al país.

        Args:
            country_code: código ISO del país (p. ej. ``'ES'``).

        Returns:
            Diccionario ``{'number': ..., 'type': ...}``.
        """
        generator = self._id_generators.get(country_code)
        if generator is None:
            generator = self._id_ar_dni
        return {
            "number": generator(),
            "type": self.countries[country_code]["id_type"],  # type: ignore[index]
        }

    # ===================================================================
    # TARJETAS (algoritmo de Luhn optimizado)
    # ===================================================================
    #: Tipos de tarjeta: nombre -> (prefijos, longitud, longitud CVV)
    CARD_TYPES: dict[str, tuple] = {
        "VISA": (["4"], 16, 3),
        "MASTERCARD": (["51", "52", "53", "54", "55", "2221", "2222",
                        "2223", "2224", "2225", "2226", "2227", "2228",
                        "2229"], 16, 3),
        "AMEX": (["34", "37"], 15, 4),
        "DISCOVER": (["6011", "65"], 16, 3),
    }
    _CARD_NAMES: list[str] = list(CARD_TYPES)

    @staticmethod
    def _luhn_checksum(partial: str) -> int:
        """Calcula el dígito de control Luhn para el número ``partial``.

        Optimización: una sola pasada con la paridad precomputada en lugar
        de recorrer la cadena en orden inverso.
        """
        parity = len(partial) % 2
        total = 0
        for i, ch in enumerate(partial):
            d = int(ch)
            if i % 2 == parity:
                d *= 2
                if d > 9:
                    d -= 9
            total += d
        return (10 - total % 10) % 10

    @staticmethod
    def is_valid_luhn(number: str) -> bool:
        """Valida si ``number`` cumple el algoritmo de Luhn."""
        try:
            return IdentityGenerator._luhn_checksum(number[:-1]) == int(number[-1])
        except (ValueError, IndexError):
            return False

    def generate_card(self, card_type: str | None = None) -> dict[str, Any]:
        """Genera una tarjeta de crédito válida (Luhn) para pruebas.

        Args:
            card_type: ``'VISA'``, ``'MASTERCARD'``, ``'AMEX'`` o
                ``'DISCOVER'``; ``None`` elige al azar.

        Returns:
            Diccionario con ``number``, ``formatted``, ``type``,
            ``exp_month``, ``exp_year``, ``exp_date`` y ``cvv``.
        """
        if card_type is None:
            card_type = random.choice(self._CARD_NAMES)
        elif card_type not in self.CARD_TYPES:
            raise ValueError(
                f"Tipo de tarjeta desconocido: {card_type}. "
                f"Válidos: {self._CARD_NAMES}"
            )

        prefixes, length, cvv_len = self.CARD_TYPES[card_type]
        prefix = random.choice(prefixes)
        remaining = length - len(prefix) - 1  # -1 para el dígito de control
        partial = prefix + _random_digits(remaining)
        number = partial + str(self._luhn_checksum(partial))

        if card_type == "AMEX":
            formatted = f"{number[:4]} {number[4:10]} {number[10:]}"
        else:
            formatted = " ".join(number[i:i + 4] for i in range(0, length, 4))

        exp_month = random.randint(1, 12)
        exp_year = random.randint(datetime.now().year + 1, datetime.now().year + 6)
        cvv = _random_digits(cvv_len)

        return {
            "number": number,
            "formatted": formatted,
            "type": card_type,
            "exp_month": exp_month,
            "exp_year": exp_year,
            "exp_date": f"{exp_month:02d}/{str(exp_year)[-2:]}",
            "cvv": cvv,
        }

    # ===================================================================
    # CONTACTO
    # ===================================================================
    _EMAIL_DOMAINS: list[str] = [
        "gmail.com", "outlook.com", "yahoo.com", "protonmail.com",
        "tutanota.com", "hotmail.com", "icloud.com", "zoho.com",
        "gmx.com", "mail.com", "proton.me", "pm.me", "duck.com",
    ]

    def generate_email(self, first: str, last1: str, last2: str,
                       country_code: str = "ES") -> str:
        """Genera un email realista a partir de un nombre completo.

        Mezcla dominios globales con proveedores locales del país para
        mayor coherencia geográfica.
        """
        data = self.countries[country_code]  # type: ignore[index]
        local_domains = data.get("email_domains", [])  # type: ignore[union-attr]
        domains = local_domains + self._EMAIL_DOMAINS
        f, l1, l2 = _slugify(first), _slugify(last1), _slugify(last2[:2])
        domain = random.choice(domains)
        sep = random.choice((".", "_", "", "-"))
        year = random.randint(1970, 2015)

        variants = (
            f"{f}{sep}{l1}{sep}{l2}",
            f"{f}{l1}{random.randint(1, 99)}",
            f"{f}{sep}{l1}",
            f"{l1}{sep}{f}{random.randint(1, 99)}",
            f"{f}{l1}{year}",
            f"{f[0]}{l1}{l2}",
            f"{f}{l1[0]}{random.randint(1, 99)}",
        )
        return f"{random.choice(variants)}@{domain}"

    def generate_phone(self, country_code: str) -> str:
        """Genera un teléfono con el prefijo y formato del país."""
        data = self.countries[country_code]  # type: ignore[index]
        first_choices, total_len = data["phone"]  # type: ignore[misc]
        first = random.choice(first_choices)  # type: ignore[arg-type]
        rest_len = total_len - len(first)  # type: ignore[arg-type]
        return f"{data['phone_prefix']}{first}{_random_digits(rest_len)}"

    def generate_address(self, country_code: str) -> dict[str, str]:
        """Genera una dirección completa del país indicado."""
        data = self.countries[country_code]  # type: ignore[index]
        idx = random.randrange(len(data["cities"]))  # type: ignore[arg-type]
        city = data["cities"][idx]  # type: ignore[index]
        region = data["regions"][idx]  # type: ignore[index]
        street = random.choice(data["streets"])  # type: ignore[arg-type]
        number = random.randint(1, 999)
        postal = data["postal_codes"][idx]  # type: ignore[index]
        country_name = data["name"]  # type: ignore[index]

        return {
            "street": street,
            "number": number,
            "city": city,
            "region": region,
            "postal_code": postal,
            "country": country_name,
            "full": f"{street} {number}, {city}, {postal}, {country_name}",
        }

    def generate_birthdate(
        self, age_min: int = 18, age_max: int = 65, age: int | None = None
    ) -> dict[str, Any]:
        """Genera una fecha de nacimiento y la edad derivada.

        Args:
            age_min: edad mínima si ``age`` es ``None``.
            age_max: edad máxima si ``age`` es ``None``.
            age: edad fija (opcional); si se pasa se ignora el rango.
        """
        if age is None:
            age = random.randint(age_min, age_max)
        birth_year = datetime.now().year - age
        birth_month = random.randint(1, 12)
        birth_day = random.randint(1, 28)
        dob = datetime(birth_year, birth_month, birth_day)
        return {
            "date": dob.strftime("%d/%m/%Y"),
            "age": age,
            "iso": dob.isoformat(),
        }

    # ===================================================================
    # ACCESO A SISTEMAS
    # ===================================================================
    def generate_username(self, first: str, last1: str, last2: str) -> str:
        """Genera un nombre de usuario basado en el nombre completo."""
        f, l1, l2 = _slugify(first), _slugify(last1), _slugify(last2[:2])
        variants = (
            f"{f}{l1}{l2}",
            f"{l1}{f}{random.randint(1, 99)}",
            f"{f}.{l1}{random.randint(1, 99)}",
            f"{l1}{l2}{f[0]}",
            f"{f[0]}{l1}{l2}",
            f"{l1}{f}{l2}",
            f"{f}{random.randint(100, 999)}",
        )
        return random.choice(variants)

    def generate_password(self, length: int = 16) -> str:
        """Genera una contraseña segura usando ``secrets`` (no predecible)."""
        length = max(12, length)
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*()_+-="
        return "".join(secrets.choice(alphabet) for _ in range(length))

    # ===================================================================
    # DATOS FÍSICOS / DEMOGRÁFICOS
    # ===================================================================
    _BLOOD_TYPES: list[str] = ["O+", "A+", "B+", "AB+", "O-", "A-", "B-", "AB-"]
    _OCCUPATIONS: list[str] = [
        "Software Engineer", "Teacher", "Nurse", "Accountant", "Sales Manager",
        "Mechanical Engineer", "Lawyer", "Graphic Designer", "Chef",
        "Police Officer", "Data Analyst", "Pharmacist", "Architect",
        "Electrician", "Marketing Specialist", "Physician", "Logistics Coordinator",
        "Web Developer", "Financial Analyst", "Civil Engineer", "Retail Manager",
        "Customer Support Agent", "HR Specialist", "Biologist", "Truck Driver",
    ]
    _EDUCATION_LEVELS: list[str] = [
        "High School", "Technical Diploma", "Bachelor's Degree",
        "Master's Degree", "Doctorate",
    ]
    _MARITAL_STATUS: list[str] = ["Single", "Married", "Divorced", "Widowed"]

    #: Ratios de variabilidad para simular un mosaico realista de personas
    MINOR_RATIO: float = 0.18          # % de menores de edad
    MINOR_MIN_AGE: int = 13
    MINOR_MAX_AGE: int = 17
    ADULT_MIN_AGE: int = 18
    ADULT_MAX_AGE: int = 65
    MEDICAL_RATIO: float = 0.60        # % de perfiles con datos médicos
    CARD_RATIO: float = 0.70           # % de adultos con tarjeta

    def generate_physical(self, gender: str) -> dict[str, Any]:
        """Genera datos físicos (sangre, estatura, peso) coherentes."""
        if gender == "M":
            height = random.randint(165, 193)
            weight = random.randint(62, 105)
        else:
            height = random.randint(152, 178)
            weight = random.randint(48, 88)
        return {
            "blood_type": random.choice(self._BLOOD_TYPES),
            "height_cm": height,
            "weight_kg": weight,
        }

    def generate_occupation(self) -> dict[str, str]:
        """Genera ocupación y nivel educativo."""
        return {
            "occupation": random.choice(self._OCCUPATIONS),
            "education": random.choice(self._EDUCATION_LEVELS),
            "marital_status": random.choice(self._MARITAL_STATUS),
        }

    def generate_family(
        self, country_code: str, age: int,
        paternal_last: str | None = None,
        maternal_last: str | None = None,
    ) -> dict[str, Any]:
        """Genera el núcleo familiar con nombres de la misma región.

        Los apellidos de los padres se heredan del sujeto para mantener la
        coherencia: el padre comparte el apellido paterno (``paternal_last``)
        y la madre el materno (``maternal_last``). Si no se pasan, se eligen
        al azar.
        """
        region = _REGIONS.get(country_code, "spanish")
        pool = _NAME_DATA[region]

        paternal_last = paternal_last or random.choice(pool["last"])
        maternal_last = maternal_last or random.choice(pool["last"])

        children: list[dict[str, Any]] = []
        if age >= 24:
            child_count = random.choices([0, 1, 2, 3], weights=[45, 30, 20, 5])[0]
            for _ in range(child_count):
                c_gender = random.choice(("M", "F"))
                c_name = random.choice(
                    pool["male"] if c_gender == "M" else pool["female"])
                c_age = random.randint(1, max(1, age - 22))
                children.append({
                    "name": f"{c_name} {paternal_last}",
                    "gender": c_gender,
                    "age": c_age,
                })

        father = random.choice(pool["male"]) + " " + paternal_last
        mother = random.choice(pool["female"]) + " " + maternal_last

        spouse = None
        if random.random() < 0.65 and age >= 22:
            s_gender = "F" if random.choice(("M", "F")) == "M" else "M"
            # pareja con apellido distinto del propio (realismo)
            spouse = {
                "name": random.choice(
                    pool["male"] if s_gender == "M" else pool["female"])
                + " " + random.choice(pool["last"]),
                "gender": s_gender,
            }

        return {
            "children": children,
            "father": father,
            "mother": mother,
            "spouse": spouse,
            "siblings": [],  # se rellena en SynthWorld cuando aplica
        }

    # ===================================================================
    # DATOS DIGITALES (IP, ISP, dispositivo)
    # ===================================================================
    @staticmethod
    def _mac_octet() -> str:
        return f"{random.randint(0, 255):02x}"

    def generate_ip(self, country_code: str) -> dict[str, str]:
        """Genera una dirección IPv4/IPv6 e ISP acordes al país."""
        data = self.countries[country_code]  # type: ignore[index]
        prefix = random.choice(data["ip_ranges"])  # type: ignore[arg-type]
        ipv4 = f"{prefix}.{random.randint(1, 254)}.{random.randint(1, 254)}"
        ipv6 = ":".join(f"{random.randint(0, 0xFFFF):x}"
                        for _ in range(4)) + "::"
        mac = ":".join(self._mac_octet() for _ in range(6))
        return {
            "ipv4": ipv4,
            "ipv6": ipv6,
            "isp": random.choice(data["isps"]),  # type: ignore[arg-type]
            "mac": mac,
            "user_agent": random.choice([
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Gecko/20100101",
                "Mozilla/5.0 (Linux; Android 13; Pixel 7) Mobile Safari/537.36",
                "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) Safari",
            ]),
        }

    # ===================================================================
    # ACTIVOS (propiedades y vehículos)
    # ===================================================================
    _PROPERTY_TYPES: list[str] = ["Apartment", "House", "Townhouse", "Villa",
                                  "Condo", "Studio"]
    _VEHICLE_MODELS: dict[str, list[str]] = {
        "TOYOTA": ["Corolla", "Camry", "RAV4", "Hilux", "Yaris"],
        "HONDA": ["Civic", "Accord", "CR-V", "Fit"],
        "FORD": ["Focus", "Fiesta", "Escape", "Mustang", "Ranger"],
        "CHEVROLET": ["Cruze", "Malibu", "Spark", "Aveo", "Silverado"],
        "NISSAN": ["Sentra", "Altima", "March", "Versa", "Frontier"],
        "VOLKSWAGEN": ["Golf", "Jetta", "Passat", "Tiguan", "Polo"],
        "RENAULT": ["Clio", "Megane", "Duster", "Logan", "Captur"],
        "PEUGEOT": ["208", "308", "3008", "2008"],
        "BMW": ["320i", "X3", "X5", "M3"],
        "MERCEDES": ["C200", "E220", "GLC", "A180"],
    }

    def generate_properties(
        self, country_code: str, city: str, region: str, postal: str,
        is_minor: bool = False
    ) -> list[dict[str, Any]]:
        """Genera 0-3 propiedades en la misma ciudad de residencia."""
        if is_minor:
            return []
        data = self.countries[country_code]  # type: ignore[index]
        currency_code, symbol = data["currency"]  # type: ignore[misc]
        count = random.choices([0, 1, 2], weights=[40, 45, 15])[0]
        props: list[dict[str, Any]] = []
        for _ in range(count):
            street = random.choice(data["streets"])  # type: ignore[arg-type]
            props.append({
                "type": random.choice(self._PROPERTY_TYPES),
                "address": f"{street} {random.randint(1, 999)}",
                "city": city,
                "region": region,
                "postal_code": postal,
                "value": random.randint(50_000, 900_000),
                "currency": currency_code,
                "symbol": symbol,
            })
        return props

    def generate_vehicles(
        self, country_code: str, is_minor: bool = False
    ) -> list[dict[str, Any]]:
        """Genera 0-2 vehículos con matrícula local (sin vehículos para menores)."""
        if is_minor:
            return []
        data = self.countries[country_code]  # type: ignore[index]
        brands = data["vehicle_brands"]  # type: ignore[arg-type]
        count = random.choices([0, 1, 2], weights=[50, 40, 10])[0]
        vehicles: list[dict[str, Any]] = []
        for _ in range(count):
            brand = random.choice(brands)
            brand_upper = brand.upper().replace(" ", "")
            model_pool = self._VEHICLE_MODELS.get(brand_upper)
            model = random.choice(model_pool) if model_pool else "Generic"
            vehicles.append({
                "make": brand,
                "model": model,
                "year": random.randint(2005, datetime.now().year),
                "color": random.choice(["White", "Black", "Silver", "Blue",
                                        "Red", "Gray", "Green"]),
                "plate": self._generate_plate(country_code),
            })
        return vehicles

    @staticmethod
    def _generate_plate(country_code: str) -> str:
        """Genera una matrícula con formato aproximado al país."""
        letters = "ABCDEFGHJKLMNPRSTUVWXYZ"
        if country_code in ("US", "CA"):
            return (f"{random.randint(1, 9)}{random.choice(letters)}"
                    f"{random.choice(letters)}{random.randint(100, 999)}")
        if country_code == "UK":
            return (f"{random.choice(letters)}{random.choice(letters)}"
                    f"{random.randint(10, 99)} "
                    f"{random.choice(letters)}{random.choice(letters)}"
                    f"{random.randint(10, 99)}")
        if country_code == "JP":
            return (f"{random.choice(letters)}{random.randint(10, 99)}"
                    f"-{random.randint(10, 99)}")
        if country_code == "CN":
            return (f"{random.choice(letters)}{random.randint(10, 99)}"
                    f"{random.choice(letters)}"
                    f"{random.randint(1000, 9999)}")
        if country_code == "BR":
            return (f"{random.choice(letters)}{random.choice(letters)}"
                    f"{random.choice(letters)}{random.randint(1, 9)}"
                    f"{random.choice(letters)}{random.randint(10, 99)}")
        # general format XX 1234 ZZ / 1234 BCD (Europe / LatAm)
        if country_code in ("ES", "AR", "CL", "PE", "MX"):
            return (f"{random.randint(1000, 9999)} "
                    f"{random.choice(letters)}{random.choice(letters)}"
                    f"{random.choice(letters)}")
        return (f"{random.choice(letters)}{random.choice(letters)}"
                f"-{random.randint(100, 999)}-{random.choice(letters)}"
                f"{random.choice(letters)}")

    # ===================================================================
    # ORQUESTACIÓN
    # ===================================================================
    def generate(
        self, country_code: str = "ES", include_card: bool = True
    ) -> dict[str, Any]:
        """Genera una identidad sintética completa.

        La variabilidad es intencional para simular un mosaico realista de
        personas: algunos son menores de edad, otros no tienen tarjeta y en
        algunos perfiles no constan datos médicos (altura, peso, sangre).

        Args:
            country_code: código ISO del país.
            include_card: si se permite incluir datos financieros (la
                decisión final es aleatoria y nunca aplica a menores).

        Returns:
            Diccionario anidado con las secciones ``personal``,
            ``contact``, ``family``, ``digital``, ``assets``,
            ``financial`` (opcional), ``system`` y ``metadata``.
        """
        if country_code not in self.countries:
            country_code = "ES"
            logger.warning("Código de país inválido; se usó ES.")

        name = self.generate_name(country_code=country_code)

        # Edad: ~18% menores de edad, resto adultos
        is_minor = random.random() < self.MINOR_RATIO
        if is_minor:
            age = random.randint(self.MINOR_MIN_AGE, self.MINOR_MAX_AGE)
        else:
            age = random.randint(self.ADULT_MIN_AGE, self.ADULT_MAX_AGE)
        birth = self.generate_birthdate(age=age)

        address = self.generate_address(country_code)
        id_data = self.generate_id(country_code)

        # Datos médicos: solo en ~60% de los perfiles
        physical: dict[str, Any] | None = None
        if random.random() < self.MEDICAL_RATIO:
            physical = self.generate_physical(name["gender"])

        # Ocupación coherente con la edad
        if is_minor:
            occupation = {
                "occupation": "Student",
                "education": "High School",
                "marital_status": "Single",
            }
        else:
            occupation = self.generate_occupation()

        family = self.generate_family(
            country_code, birth["age"],
            paternal_last=name["last1"], maternal_last=name["last2"])

        personal: dict[str, Any] = {
            "first_name": name["first"],
            "last_name": f"{name['last1']} {name['last2']}",
            "full_name": name["full"],
            "full_name_short": name["full_short"],
            "gender": name["gender"],
            "age": birth["age"],
            "dob": birth["date"],
            "country": address["country"],
            "country_code": country_code,
            "national_id": id_data["number"],
            "id_type": id_data["type"],
            "occupation": occupation["occupation"],
            "education": occupation["education"],
            "marital_status": occupation["marital_status"],
        }
        if physical:
            personal["blood_type"] = physical["blood_type"]
            personal["height_cm"] = physical["height_cm"]
            personal["weight_kg"] = physical["weight_kg"]

        identity: dict[str, Any] = {
            "id": (f"ID-{datetime.now().strftime('%Y%m%d%H%M%S')}"
                   f"-{random.randint(1000, 9999)}"),
            "personal": personal,
            "contact": {
                "email": self.generate_email(name["first"], name["last1"],
                                             name["last2"], country_code),
                "phone": self.generate_phone(country_code),
                "address": address["full"],
                "street": address["street"],
                "street_number": address["number"],
                "city": address["city"],
                "postal_code": address["postal_code"],
            },
            "family": {
                **family,
                "spouse": (family["spouse"]["name"]
                           if family["spouse"] else None),
            },
            "digital": self.generate_ip(country_code),
            "assets": {
                "properties": self.generate_properties(
                    country_code, address["city"],
                    address["region"], address["postal_code"],
                    is_minor=is_minor),
                "vehicles": self.generate_vehicles(country_code,
                                                   is_minor=is_minor),
            },
            "system": {
                "username": self.generate_username(name["first"], name["last1"],
                                                   name["last2"]),
                "password": self.generate_password(),
                "created_at": datetime.now().isoformat(),
            },
            "metadata": {
                "mined_by": f"IdentityGenerator {VERSION}",
            },
        }

        # Tarjeta: nunca para menores, y solo en ~70% de los adultos
        if include_card and not is_minor and random.random() < self.CARD_RATIO:
            identity["financial"] = self.generate_card()

        return identity

    def generate_batch(
        self, count: int = 10, country: str = "ES"
    ) -> list[dict[str, Any]]:
        """Genera ``count`` identidades en un solo lote (list comprehension)."""
        return [self.generate(country) for _ in range(count)]
