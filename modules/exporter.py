"""Exportación de identidades a múltiples formatos.

Formatos soportados: JSON, CSV, SQLite, Excel (``openpyxl``) y PDF
(``fpdf2``). Los dos últimos usan *imports perezosos*: si la librería no
está instalada se lanza un error claro en lugar de romper la importación
del módulo.
"""

from __future__ import annotations

import csv
import json
import logging
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from config import EXPORT_DIR

logger = logging.getLogger(__name__)


class Exporter:
    """Exporta listas de identidades a distintos formatos.

    Args:
        export_dir: carpeta destino de las exportaciones.
    """

    def __init__(self, export_dir: Path | None = None) -> None:
        self.export_dir = Path(export_dir) if export_dir else EXPORT_DIR
        self.export_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _timestamp(self) -> str:
        """Marca de tiempo para nombres de archivo únicos."""
        return datetime.now().strftime("%Y%m%d_%H%M%S")

    def _resolve_path(self, filename: str | None, ext: str) -> Path:
        """Devuelve la ruta completa dentro de ``export_dir``."""
        name = filename if filename else f"export_{self._timestamp()}.{ext}"
        return self.export_dir / name

    @staticmethod
    def _flatten_dict(d: dict[str, Any], parent_key: str = "",
                      sep: str = "_") -> dict[str, Any]:
        """Aplana un diccionario anidado: ``{'a': {'b': 1}}`` -> ``{'a_b': 1}``."""
        items: dict[str, Any] = {}
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.update(Exporter._flatten_dict(v, new_key, sep))
            elif isinstance(v, list):
                items[new_key] = json.dumps(v, ensure_ascii=False)
            else:
                items[new_key] = v
        return items

    # ------------------------------------------------------------------
    # JSON
    # ------------------------------------------------------------------
    def to_json(self, data: list[dict[str, Any]],
                filename: str | None = None) -> str:
        """Exporta los datos a JSON (UTF-8, indentado)."""
        filepath = self._resolve_path(filename, "json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        logger.info("Exportado JSON a %s", filepath)
        return str(filepath)

    # ------------------------------------------------------------------
    # CSV
    # ------------------------------------------------------------------
    def to_csv(self, data: list[dict[str, Any]],
               filename: str | None = None) -> str | None:
        """Exporta a CSV aplanando los diccionarios anidados."""
        if not data:
            logger.warning("Sin datos para exportar a CSV")
            return None
        filepath = self._resolve_path(filename, "csv")
        flattened = [self._flatten_dict(item) for item in data]
        keys: list[str] = []
        for item in flattened:
            for k in item:
                if k not in keys:
                    keys.append(k)
        with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=keys,
                                    extrasaction="ignore")
            writer.writeheader()
            writer.writerows(flattened)
        logger.info("Exportado CSV a %s", filepath)
        return str(filepath)

    # ------------------------------------------------------------------
    # SQLite
    # ------------------------------------------------------------------
    def to_sqlite(self, data: list[dict[str, Any]],
                  db_name: str | None = None) -> str | None:
        """Exporta a una base SQLite con la tabla ``identities``."""
        if not data:
            logger.warning("Sin datos para exportar a SQLite")
            return None
        filepath = self._resolve_path(db_name, "db")
        conn = sqlite3.connect(filepath)
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS identities (
                    id TEXT PRIMARY KEY,
                    full_name TEXT,
                    age INTEGER,
                    country TEXT,
                    email TEXT,
                    phone TEXT,
                    address TEXT,
                    username TEXT,
                    card_number TEXT,
                    card_type TEXT,
                    created_at TEXT
                )
            """)
            rows = [(d.get("id", ""),
                     d["personal"]["full_name"],
                     d["personal"]["age"],
                     d["personal"]["country"],
                     d["contact"]["email"],
                     d["contact"]["phone"],
                     d["contact"]["address"],
                     d["system"]["username"],
                     d.get("financial", {}).get("number", ""),
                     d.get("financial", {}).get("type", ""),
                     d["system"]["created_at"]) for d in data]
            conn.executemany(
                """INSERT OR REPLACE INTO identities
                   (id, full_name, age, country, email, phone, address,
                    username, card_number, card_type, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", rows)
            conn.commit()
        finally:
            conn.close()
        logger.info("Exportado SQLite a %s", filepath)
        return str(filepath)

    # ------------------------------------------------------------------
    # Excel
    # ------------------------------------------------------------------
    def to_excel(self, data: list[dict[str, Any]],
                 filename: str | None = None) -> str | None:
        """Exporta a Excel (XLSX) con una hoja por conjunto de datos.

        Requiere ``openpyxl``.
        """
        if not data:
            logger.warning("Sin datos para exportar a Excel")
            return None
        try:
            import openpyxl
            from openpyxl.styles import Font
        except ImportError as exc:
            raise ImportError(
                "Excel requiere 'openpyxl': pip install openpyxl") from exc

        filepath = self._resolve_path(filename, "xlsx")
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Identities"

        # Encabezados desde las claves del primer registro aplanado
        first = self._flatten_dict(data[0])
        headers = list(first.keys())
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True)

        for item in data:
            flat = self._flatten_dict(item)
            ws.append([flat.get(h, "") for h in headers])

        # Ancho aproximado de columnas
        for i, h in enumerate(headers, start=1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = \
                min(45, max(12, len(h) + 4))

        wb.save(filepath)
        logger.info("Exportado Excel a %s", filepath)
        return str(filepath)

    # ------------------------------------------------------------------
    # PDF
    # ------------------------------------------------------------------
    def to_pdf(self, data: list[dict[str, Any]],
               filename: str | None = None) -> str | None:
        """Genera un PDF con el listado de identidades.

        Requiere ``fpdf2``.
        """
        if not data:
            logger.warning("Sin datos para exportar a PDF")
            return None
        try:
            from fpdf import FPDF
        except ImportError as exc:
            raise ImportError(
                "PDF requiere 'fpdf2': pip install fpdf2") from exc

        filepath = self._resolve_path(filename, "pdf")
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 16)
        pdf.cell(0, 10, "OSINT Persona Research - Identity Report",
                 ln=True, align="C")
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 8, f"Mined: {datetime.now().isoformat(timespec='seconds')}",
                 ln=True, align="C")
        pdf.ln(6)

        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 8, f"Total records: {len(data)}", ln=True)
        pdf.ln(2)

        pdf.set_font("Helvetica", "B", 9)
        headers = ["Name", "Age", "Country", "Email", "Phone"]
        col_w = [45, 12, 25, 55, 45]
        for h, w in zip(headers, col_w, strict=True):
            pdf.cell(w, 7, h, border=1)
        pdf.ln()

        pdf.set_font("Helvetica", "", 8)
        for d in data:
            personal = d["personal"]
            contact = d["contact"]
            row = [personal["full_name"][:28], str(personal["age"]),
                   personal["country"], contact["email"][:24],
                   contact["phone"][:20]]
            for value, w in zip(row, col_w, strict=True):
                pdf.cell(w, 6, value, border=1)
            pdf.ln()
            if pdf.get_y() > 270:
                pdf.add_page()
                pdf.set_font("Helvetica", "B", 9)
                for h, w in zip(headers, col_w, strict=True):
                    pdf.cell(w, 7, h, border=1)
                pdf.ln()
                pdf.set_font("Helvetica", "", 8)

        pdf.output(str(filepath))
        logger.info("Exportado PDF a %s", filepath)
        return str(filepath)

    # ------------------------------------------------------------------
    # Reportes
    # ------------------------------------------------------------------
    def generate_report(self, data: list[dict[str, Any]]) -> dict[str, Any]:
        """Genera un reporte estadístico de las identidades."""
        if not data:
            return {"error": "No data"}

        ages = [d["personal"]["age"] for d in data]
        countries: dict[str, int] = {}
        genders = {"M": 0, "F": 0}
        card_types: dict[str, int] = {}
        regions: dict[str, int] = {}

        for identity in data:
            country = identity["personal"]["country"]
            countries[country] = countries.get(country, 0) + 1

            gender = identity["personal"]["gender"]
            if gender in genders:
                genders[gender] += 1

            region = identity.get("contact", {}).get("region")
            if region:
                regions[region] = regions.get(region, 0) + 1

            if "financial" in identity:
                ctype = identity["financial"].get("type", "Unknown")
                card_types[ctype] = card_types.get(ctype, 0) + 1

        return {
            "total_identities": len(data),
            "average_age": round(sum(ages) / len(ages), 1),
            "min_age": min(ages),
            "max_age": max(ages),
            "countries": countries,
            "genders": genders,
            "card_types": card_types,
            "regions": regions,
            "mined_at": datetime.now().isoformat(),
        }
