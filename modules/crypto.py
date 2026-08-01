"""Encryption/decryption manager and sensitive-data masking.

Uses Fernet (AES-128-CBC + HMAC-SHA256) with a PBKDF2-derived key.
All handled data is synthetic and used for research/testing only.

IMPROVEMENTS over the original version:
  * ``pathlib`` paths (robust on Windows).
  * Configurable key and salt from ``config``.
  * Full masking (name, national ID, address, username, password,
    email, phone, card, CVV, IP, MAC, family, plates).
  * ``encrypt_str`` / ``decrypt_str`` helpers for loose strings.
"""

from __future__ import annotations

import base64
import json
import logging
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from config import ENCRYPTION_KEY, ENCRYPTION_SALT

logger = logging.getLogger(__name__)


class CryptoManager:
    """Cifra/descifra datos con Fernet y enmascara información sensible.

    Args:
        key: clave maestra (cadena). Por defecto ``config.ENCRYPTION_KEY``.
        salt: salt fijo para la derivación PBKDF2.
    """

    def __init__(self, key: str | None = None,
                 salt: bytes = ENCRYPTION_SALT) -> None:
        self.key = key or ENCRYPTION_KEY
        self.salt = salt
        self.fernet: Fernet = self._derive_key()

    def _derive_key(self) -> Fernet:
        """Deriva una clave de 32 bytes con PBKDF2-HMAC-SHA256."""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=self.salt,
            iterations=100_000,
        )
        key_bytes = kdf.derive(self.key.encode("utf-8"))
        return Fernet(base64.urlsafe_b64encode(key_bytes))

    # ------------------------------------------------------------------
    # Cifrado de objetos
    # ------------------------------------------------------------------
    def encrypt(self, data: dict | list | str) -> bytes:
        """Cifra un diccionario, lista o cadena y devuelve bytes."""
        payload = data if isinstance(data, str) else json.dumps(data)
        return self.fernet.encrypt(payload.encode("utf-8"))

    def decrypt(self, encrypted_data: bytes) -> Any:
        """Descifra datos cifrados con :meth:`encrypt`."""
        decrypted = self.fernet.decrypt(encrypted_data).decode("utf-8")
        try:
            return json.loads(decrypted)
        except json.JSONDecodeError:
            return decrypted

    # ------------------------------------------------------------------
    # Cifrado de cadenas
    # ------------------------------------------------------------------
    def encrypt_str(self, value: str) -> str:
        """Cifra una cadena y la devuelve en base64 (token Fernet)."""
        return self.fernet.encrypt(value.encode("utf-8")).decode("utf-8")

    def decrypt_str(self, token: str) -> str:
        """Descifra un token producido por :meth:`encrypt_str`."""
        return self.fernet.decrypt(token.encode("utf-8")).decode("utf-8")

    # ------------------------------------------------------------------
    # Cifrado de archivos
    # ------------------------------------------------------------------
    def encrypt_file(self, filepath: str | Path,
                     output: str | Path | None = None) -> str:
        """Cifra un archivo JSON completo.

        Args:
            filepath: archivo JSON de entrada.
            output: archivo de salida; por defecto ``<file>.encrypted``.

        Returns:
            Ruta del archivo cifrado.
        """
        src = Path(filepath)
        dest = Path(output) if output else src.with_suffix(src.suffix + ".encrypted")
        with open(src, encoding="utf-8") as f:
            data = json.load(f)
        dest.write_bytes(self.encrypt(data))
        logger.info("Archivo cifrado: %s -> %s", src, dest)
        return str(dest)

    def decrypt_file(self, filepath: str | Path,
                     output: str | Path | None = None) -> str:
        """Descifra un archivo cifrado a JSON.

        Args:
            filepath: archivo cifrado de entrada.
            output: salida JSON; por defecto ``<file>.decrypted.json``.

        Returns:
            Ruta del archivo descifrado.
        """
        src = Path(filepath)
        dest = Path(output) if output else src.with_name(
            src.stem + ".decrypted.json")
        data = self.decrypt(src.read_bytes())
        with open(dest, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        logger.info("Archivo descifrado: %s -> %s", src, dest)
        return str(dest)

    # ------------------------------------------------------------------
    # Enmascarado
    # ------------------------------------------------------------------
    @staticmethod
    def _mask_value(value: str, keep_start: int = 3,
                    keep_end: int = 2) -> str:
        """Enmascara el interior de una cadena conservando sus extremos."""
        if len(value) <= keep_start + keep_end:
            return "*" * len(value)
        hidden = len(value) - keep_start - keep_end
        return f"{value[:keep_start]}{'*' * hidden}{value[-keep_end:]}"

    def mask_sensitive_data(self, identity: dict[str, Any]) -> dict[str, Any]:
        """Devuelve una copia de la identidad con los datos sensibles ocultos.

        No modifica el diccionario original.
        """
        masked = json.loads(json.dumps(identity))  # deep copy

        personal = masked.get("personal", {})
        if "full_name" in personal:
            personal["full_name"] = self._mask_value(personal["full_name"],
                                                     keep_start=0, keep_end=0)
        if "national_id" in personal:
            personal["national_id"] = self._mask_value(personal["national_id"],
                                                       keep_end=2)

        contact = masked.get("contact", {})
        if "email" in contact:
            local, _, domain = contact["email"].partition("@")
            contact["email"] = f"{self._mask_value(local, 3, 0)}****@{domain}"
        if "phone" in contact:
            contact["phone"] = self._mask_value(contact["phone"], 3, 3)
        if "address" in contact:
            contact["address"] = "***"

        financial = masked.get("financial", {})
        if "number" in financial:
            financial["number"] = f"**** **** **** {financial['number'][-4:]}"
        if "formatted" in financial:
            financial["formatted"] = "**** **** **** " + financial["formatted"][-4:]
        if "cvv" in financial:
            financial["cvv"] = "***"

        system = masked.get("system", {})
        if "username" in system:
            system["username"] = self._mask_value(system["username"], 2, 2)
        if "password" in system:
            system["password"] = "*" * 8

        # Digital footprint
        digital = masked.get("digital", {})
        if "ipv4" in digital:
            octets = digital["ipv4"].split(".")
            if len(octets) == 4:
                digital["ipv4"] = f"{octets[0]}.{octets[1]}.*.*"
        if "ipv6" in digital:
            digital["ipv6"] = "****:****:****:****::"
        if "mac" in digital:
            digital["mac"] = "**:**:**:**:**:**"

        # Family (spouse and children are PII too)
        family = masked.get("family", {})
        if family.get("spouse"):
            family["spouse"] = self._mask_value(str(family["spouse"]), 2, 2)
        if family.get("father"):
            family["father"] = self._mask_value(str(family["father"]), 2, 2)
        if family.get("mother"):
            family["mother"] = self._mask_value(str(family["mother"]), 2, 2)
        for child in family.get("children", []):
            if "name" in child:
                child["name"] = self._mask_value(child["name"], 1, 1)

        # Assets (license plates and addresses are identifying)
        assets = masked.get("assets", {})
        for prop in assets.get("properties", []):
            if "address" in prop:
                prop["address"] = "***"
        for vehicle in assets.get("vehicles", []):
            if "plate" in vehicle:
                vehicle["plate"] = "*****"

        return masked
