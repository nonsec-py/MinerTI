"""OSINT Persona Intelligence Console - unified research interface.

Integrates IdentityGenerator, SynthWorld, MLPredictor, CryptoManager
and Exporter into a single console interface with state management,
logging and secure storage.

RUN:
    python main.py

NOTE: all mined personas are synthetic random data used for
research, training and testing only. This tool does not collect,
store or process real personal information.
"""

from __future__ import annotations

import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

# Allow running ``python main.py`` from inside the package
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import (
    APP_NAME,
    APP_SUBTITLE,
    COUNTRIES,
    DATA_DIR,
    DEFAULT_BATCH,
    MAX_BATCH,
    MENU_COLUMN_GAP,
    MENU_MAX_WIDTH,
    ML_MODEL_PATH,
    VERSION,
)
from modules import (
    CryptoManager,
    Exporter,
    IdentityGenerator,
    MLPredictor,
    SynthWorld,
    boot_sequence,
    enable_vt,
)

logger = logging.getLogger(__name__)

_RED_BOLD = "\033[31;1m"
_RED = "\033[31m"
_WHITE = "\033[37m"
_RESET = "\033[0m"


class ResearchConsole:
    """Main console that orchestrates all research modules."""

    def __init__(self) -> None:
        self.generator = IdentityGenerator()
        self.synthworld = SynthWorld(self.generator)
        self.ml_predictor = MLPredictor()
        self.crypto = CryptoManager()
        self.exporter = Exporter()

        self.identities: list[dict[str, Any]] = []
        self.families: list[dict[str, Any]] = []
        self.communities: list[dict[str, Any]] = []

        self.state_file = DATA_DIR / "state.json"
        self._load_state(verbose=False)
        self._ensure_utf8()
        enable_vt()

        # Try to load a pre-trained ML model
        if self.ml_predictor.load_model():
            logger.info("ML model loaded (accuracy %.2f%%)",
                        self.ml_predictor.accuracy * 100)

    # ==================================================================
    # Console utilities
    # ==================================================================
    @staticmethod
    def clear_screen() -> None:
        """Clear the console per platform."""
        os.system("cls" if os.name == "nt" else "clear")

    def display_header(self) -> None:
        """Show the secure header with state counters."""
        print(f"{_RED}{'=' * 78}{_RESET}")
        print(f"  {_RED_BOLD}{APP_NAME}{_RESET}  |  v{VERSION}")
        print(f"  {_WHITE}{APP_SUBTITLE}{_RESET}")
        print(f"{_RED}{'=' * 78}{_RESET}")
        print(f"  {_WHITE}Subjects: {len(self.identities)} | "
              f"Families: {len(self.families)} | "
              f"Communities: {len(self.communities)}{_RESET}")
        print(f"{_RED}{'=' * 78}{_RESET}")

    @staticmethod
    def _input_int(prompt: str, default: int, lo: int, hi: int) -> int:
        """Read an integer with validation and a default value."""
        raw = input(prompt).strip()
        if not raw:
            return default
        try:
            value = int(raw)
        except ValueError:
            return default
        return lo if value < lo else (min(value, hi))

    def _select_country(self) -> str:
        """Show available countries and request a valid code."""
        print("\n  Countries available:")
        codes = list(COUNTRIES)
        for i in range(0, len(codes), 5):
            row = codes[i:i + 5]
            print("    " + "  ".join(
                f"[{c}] {COUNTRIES[c]['name']:<20}" for c in row))
        while True:
            code = input("\n  Country code (default ES): ").strip().upper() or "ES"
            if code in COUNTRIES:
                return code
            print(f"  [ERROR] '{code}' is not valid. Options: {', '.join(codes)}")

    def _add_identities(self, items: list[dict[str, Any]]) -> int:
        """Add identities avoiding duplicates by ``id``. Returns added count."""
        existing = {i["id"] for i in self.identities}
        added = 0
        for item in items:
            if item["id"] not in existing:
                self.identities.append(item)
                existing.add(item["id"])
                added += 1
        return added

    def _sync_worlds(self) -> None:
        """Re-sync families and communities from the synthworld index."""
        self.families = [w for w in self.synthworld.worlds
                         if w["type"] == "family"]
        self.communities = [w for w in self.synthworld.worlds
                            if w["type"] == "community"]

    # ==================================================================
    # Main menu
    # ==================================================================
    def display_menu(self) -> None:
        """Draw the categorized menu."""
        m = [
            ("IDENTITY INTELLIGENCE", [
                ("1", "Mine single person"),
                ("2", "Mine identity batch"),
            ]),
            ("SOCIAL STRUCTURE", [
                ("3", "Trace a family"),
                ("4", "Trace a community"),
                ("5", "Export community connections"),
                ("6", "View families / communities"),
            ]),
            ("ANALYSIS & ML", [
                ("7", "Dataset statistics"),
                ("8", "ML - Predict origin country"),
                ("9", "ML - Train model"),
            ]),
            ("EXPORT", [
                ("10", "Export subjects to JSON"),
                ("11", "Export subjects to CSV"),
                ("12", "Export subjects to SQLite"),
                ("13", "Export subjects to Excel"),
                ("14", "Export subjects to PDF"),
                ("15", "Statistical report"),
            ]),
            ("SECURITY", [
                ("16", "Mask sensitive data"),
                ("17", "Encrypt dataset"),
                ("18", "Decrypt dataset"),
            ]),
            ("DATA & STATE", [
                ("19", "Browse subjects"),
                ("20", "Save state"),
                ("21", "Load state"),
                ("22", "Wipe all data"),
            ]),
        ]
        print(f"\n  MAIN MENU  ({self._terminal_columns()} cols)")
        for section, items in m:
            self._draw_panel(section, items)
        print("\n    [0] Exit")

    @staticmethod
    def _terminal_columns() -> int:
        """Current terminal width in columns (defaults to 80)."""
        try:
            return os.get_terminal_size().columns
        except OSError:
            return 80

    def _draw_panel(self, section: str,
                    items: list[tuple[str, str]]) -> None:
        """Draw a boxed secure panel for one menu section."""
        total = min(self._terminal_columns(), MENU_MAX_WIDTH)
        inner = total - 2
        entries = [f"[{key}] {label}" for key, label in items]
        entry_width = max(len(entry) for entry in entries) + MENU_COLUMN_GAP
        per_row = max(1, (inner - 2) // entry_width)
        visible = f" {section} "
        fill = max(1, inner - 1 - len(visible))
        title = f"{_RED_BOLD}{visible}{_RESET}"
        print(f"  ┌─{title}─{'─' * (fill - 1)}┐")
        for i in range(0, len(entries), per_row):
            row = entries[i:i + per_row]
            body = "".join(f"{entry:<{entry_width}}" for entry in row)
            print(f"  │ {body.ljust(inner - 2)} │")
        print(f"  └{'─' * inner}┘")

    def run(self) -> None:
        """Main loop of the console."""
        handlers = {
            "1": self._mine_single, "2": self._mine_batch,
            "3": self._mine_family, "4": self._mine_community,
            "5": self._export_connections, "6": self._view_worlds,
            "7": self._analyze, "8": self._predict_country,
            "9": self._train_ml, "10": self._export("json"),
            "11": self._export("csv"), "12": self._export("sqlite"),
            "13": self._export("excel"), "14": self._export("pdf"),
            "15": self._show_report, "16": self._mask_identity,
            "17": self._encrypt_data, "18": self._decrypt_data,
            "19": self._view_identities, "20": self._save_state,
            "21": self._load_state, "22": self._clear_all,
        }
        while True:
            self.clear_screen()
            self.display_header()
            self.display_menu()
            try:
                choice = input("\n  Select an option: ").strip()
            except EOFError:
                print("\n  [EXIT] Goodbye!")
                break
            if choice == "0":
                self._save_state()
                print("\n  [EXIT] Goodbye!")
                break
            handler = handlers.get(choice)
            if handler:
                try:
                    handler()
                except KeyboardInterrupt:
                    print("\n  [INFO] Operation cancelled")
                except Exception as exc:  # noqa: BLE001 - console must not die
                    logger.error("Error on option %s: %s", choice, exc)
                    print(f"\n  [ERROR] {exc}")
            else:
                print("\n  [ERROR] Invalid option")
            input("\n  Press Enter to continue...")

    # ==================================================================
    # Identity mining
    # ==================================================================
    def _mine_single(self) -> None:
        """Mine a single identity from the synthetic noise floor."""
        country = self._select_country()
        identity = self.generator.generate(country)
        self.identities.append(identity)
        logger.info("Identity mined: %s (%s)",
                    identity["personal"]["full_name"], country)
        self._display_identity(identity, len(self.identities))

    def _mine_batch(self) -> None:
        """Mine a batch of identities."""
        country = self._select_country()
        count = self._input_int(
            f"  Number of identities (1-{MAX_BATCH}, default {DEFAULT_BATCH}): ",
            DEFAULT_BATCH, 1, MAX_BATCH)
        include_card = input("  Include card data? (y/N): ").strip().lower() == "y"

        print(f"\n  [INFO] Mining {count} identities ({country})...")
        batch = self.generator.generate_batch(count, country)
        if not include_card:
            for identity in batch:
                identity.pop("financial", None)
        added = self._add_identities(batch)
        logger.info("Batch mined: %d identities", added)
        print(f"  [OK] {added} identities mined and stored")

    def _mine_family(self) -> None:
        """Trace a coherent family."""
        country = self._select_country()
        size = self._input_int(
            "  Family size (2-8, 0 for random): ", 0, 2, 8)
        world = self.synthworld.create_family(country, size or None)
        self._add_identities(world["members"])
        self._sync_worlds()
        logger.info("Family traced: %s", world["name"])
        print(f"\n  [OK] {world['name']} ({world['size']} members)")
        for member in world["members"]:
            rel = member["relationships"]
            role = rel.get("role", rel.get("position", rel["type"]))
            print(f"     - {member['personal']['full_name']} ({role})")
        print(f"  Family connections: {len(world['connections'])}")

    def _mine_community(self) -> None:
        """Trace a community of families."""
        country = self._select_country()
        families = self._input_int("  Number of families (2-5, default 3): ",
                                   3, 2, 5)
        per_family = self._input_int(
            "  Members per family (2-6, default 4): ", 4, 2, 6)
        community = self.synthworld.create_community(country, families,
                                                     per_family)
        self._add_identities(community["members"])
        self._sync_worlds()
        logger.info("Community traced: %d families, %d members",
                    community["family_count"], community["total_members"])
        print(f"\n  [OK] Community: {community['family_count']} families, "
              f"{community['total_members']} members total, "
              f"{len(community['connections'])} inter-family links")

    def _export_connections(self) -> None:
        """Export the connection graph of a family or community."""
        self._sync_worlds()
        worlds = self.families + self.communities
        if not worlds:
            print("\n  [INFO] No families or communities yet (options 3/4)")
            return
        print("\n  Available structures:")
        for i, w in enumerate(worlds, start=1):
            kind = "FAMILY" if w["type"] == "family" else "COMMUNITY"
            print(f"    [{i}] {kind} {w['id']} - {w['name']} "
                  f"({len(w['members'])} members, "
                  f"{len(w['connections'])} edges)")
        idx = self._input_int(
            f"  Export which structure (1-{len(worlds)})? ", 1, 1, len(worlds))
        world = worlds[idx - 1]
        fmt = input("  Format (json/csv, default json): ").strip().lower()
        fmt = fmt if fmt in ("json", "csv") else "json"
        name = input("  File name (default auto): ").strip() or None
        if name:
            if not name.endswith(f".{fmt}"):
                name = f"{name}.{fmt}"
        else:
            kind = "family" if world["type"] == "family" else "community"
            name = f"{kind}_connections_{world['id']}.{fmt}"
        filepath = self.exporter.export_dir / name
        path = self.synthworld.export_connections(world, filepath, fmt)
        print(f"\n  [OK] Connection graph exported: {path}")

    def _view_worlds(self) -> None:
        """List families and communities."""
        self._sync_worlds()
        if not self.families and not self.communities:
            print("\n  [INFO] No families or communities yet (options 3/4)")
            return
        print("\n  SOCIAL STRUCTURES")
        print("=" * 78)
        if self.families:
            print(f"\n  Families ({len(self.families)}):")
            for w in self.families:
                print(f"     - {w['name']}: {w['size']} members, "
                      f"{len(w['connections'])} connections")
        if self.communities:
            print(f"\n  Communities ({len(self.communities)}):")
            for w in self.communities:
                print(f"     - {w['name']}: {w['family_count']} families, "
                      f"{w['total_members']} members, "
                      f"{len(w['connections'])} inter-family links")

    # ==================================================================
    # Visualization
    # ==================================================================
    def _display_identity(self, identity: dict[str, Any],
                          index: int | None = None) -> None:
        """Print an identity in console format."""
        personal = identity["personal"]
        contact = identity["contact"]
        family = identity.get("family", {})
        digital = identity.get("digital", {})
        assets = identity.get("assets", {})
        system = identity["system"]
        header = f"PERSON #{index}" if index else "PERSON"
        print(f"\n{'=' * 78}")
        print(f"  {header} - {system['username']}")
        print(f"{'=' * 78}")
        print(f"\n  IDENTITY: {personal['full_name']} | {personal['gender']}"
              f" | {personal['age']} yrs")
        print(f"  DOB: {personal['dob']} | Country: {personal['country']}"
              f" | Region: {contact.get('region', '')}")
        print(f"  ID: {personal['national_id']} ({personal['id_type']})")
        if "height_cm" in personal:
            print(f"  Physical: {personal['height_cm']} cm, "
                  f"{personal['weight_kg']} kg, {personal['blood_type']}")
        else:
            print("  Physical: not on record")
        print(f"  Occupation: {personal['occupation']} | "
              f"{personal['education']} | {personal['marital_status']}")
        print(f"\n  CONTACT: {contact['email']} | {contact['phone']}")
        print(f"  Address: {contact['address']}")
        if family:
            print("\n  FAMILY:")
            if family.get("father"):
                print(f"     Father: {family['father']}")
            if family.get("mother"):
                print(f"     Mother: {family['mother']}")
            if family.get("spouse"):
                print(f"     Spouse: {family['spouse']}")
            for child in family.get("children", []):
                print(f"     Child: {child['name']} "
                      f"({child['gender']}, {child['age']} yrs)")
        print("\n  DIGITAL FOOTPRINT:")
        print(f"     IP: {digital.get('ipv4', '')} | ISP: {digital.get('isp', '')}")
        print(f"     MAC: {digital.get('mac', '')}")
        if assets:
            for prop in assets.get("properties", []):
                print(f"     Property: {prop['type']} at {prop['address']}, "
                      f"{prop['city']} ({prop['symbol']}{prop['value']:,})")
            for vehicle in assets.get("vehicles", []):
                print(f"     Vehicle: {vehicle['make']} {vehicle['model']} "
                      f"({vehicle['year']}) {vehicle['plate']} "
                      f"- {vehicle['color']}")
        if "financial" in identity:
            fin = identity["financial"]
            print(f"\n  CARD: {fin['formatted']} | {fin['type']}"
                  f" | Exp: {fin['exp_date']} | CVV: {fin['cvv']}")
        else:
            print("\n  CARD: not on record")
        print(f"\n  SYSTEM: user {system['username']} | "
              f"pass {system['password']}")
        print(f"{'=' * 78}")

    def _view_identities(self) -> None:
        """Browse identities with pagination."""
        if not self.identities:
            print("\n  [INFO] No identities mined yet")
            return
        page_size, page = 10, 1
        total_pages = (len(self.identities) + page_size - 1) // page_size
        while True:
            self.clear_screen()
            self.display_header()
            start = (page - 1) * page_size
            end = min(start + page_size, len(self.identities))
            print(f"\n  IDENTITY INDEX (page {page}/{total_pages})")
            print("-" * 78)
            for i in range(start, end):
                p = self.identities[i]["personal"]
                c = self.identities[i]["contact"]
                print(f"  [{i + 1:4d}] {p['full_name'][:30]:30} "
                      f"{p['country']:20} {c['email'][:22]}")
            print("-" * 78)
            option = input("  [N] Next  [P] Prev  [V] View  [0] Back: "
                           ).strip().lower()
            if option == "n" and page < total_pages:
                page += 1
            elif option == "p" and page > 1:
                page -= 1
            elif option == "v":
                idx = self._input_int(
                    f"  Person number (1-{len(self.identities)}): ",
                    0, 1, len(self.identities))
                if idx:
                    self.clear_screen()
                    self.display_header()
                    self._display_identity(self.identities[idx - 1], idx)
                    input("\n  Press Enter to continue...")
            elif option == "0":
                break

    # ==================================================================
    # Analysis and ML
    # ==================================================================
    def _analyze(self) -> None:
        """Show the dataset statistics."""
        if not self.identities:
            print("\n  [INFO] Mine identities first (options 1/2)")
            return
        report = self.exporter.generate_report(self.identities)
        total = report["total_identities"]
        print("\n  DATASET ANALYSIS")
        print("=" * 78)
        print(f"  Total: {total} | Avg age: {report['average_age']} | "
              f"Range: {report['min_age']}-{report['max_age']}")
        print("\n  Countries:")
        for country, count in sorted(report["countries"].items(),
                                     key=lambda kv: kv[1], reverse=True):
            print(f"    {country:<26} {count:5d}  "
                  f"({count / total * 100:.1f}%)")
        print("\n  Genders: " + " | ".join(
            f"{k}: {v} ({v / total * 100:.1f}%)"
            for k, v in report["genders"].items()))
        if report["card_types"]:
            print("  Cards: " + ", ".join(
                f"{k}: {v}" for k, v in report["card_types"].items()))
        if report.get("regions"):
            print("\n  Top regions: " + ", ".join(
                f"{k}: {v}" for k, v in sorted(
                    report["regions"].items(), key=lambda kv: kv[1],
                    reverse=True)[:5]))

    def _ensure_ml(self) -> None:
        """Train the model if not ready."""
        if not self.ml_predictor.is_trained:
            print("\n  [INFO] Training ML model (may take a while)...")
            self.ml_predictor.generate_training_data()
            acc = self.ml_predictor.train()
            print(f"  [OK] Model trained. Test accuracy: {acc:.2%}")
            if self.ml_predictor.cv_scores:
                mean = (sum(self.ml_predictor.cv_scores)
                        / len(self.ml_predictor.cv_scores))
                print(f"  [CV] Mean accuracy (cross-validation): {mean:.2%}")

    def _predict_country(self) -> None:
        """Predict the origin country of an identity with ML."""
        if not self.identities:
            print("\n  [INFO] Mine identities first (options 1/2)")
            return
        self._ensure_ml()
        idx = self._input_int(
            f"  Identity to predict (1-{len(self.identities)}): ",
            1, 1, len(self.identities))
        identity = self.identities[idx - 1]
        result = self.ml_predictor.predict_from_identity(identity)

        print("\n  ORIGIN PREDICTION")
        print("=" * 78)
        print(f"  Identity: {identity['personal']['full_name']}")
        print(f"  Real country: {identity['personal']['country']}")
        print(f"  Predicted country: {result['predicted_country']} "
              f"({result['confidence']:.2%})")
        print("  Top-3:")
        for country, prob in result["top3"]:
            print(f"    {country:<26} {prob:.2%}")

    def _train_ml(self) -> None:
        """Train the ML model with configurable size."""
        count = self._input_int(
            "  Training samples (default 1000): ",
            1000, 100, 50000)
        print(f"\n  [INFO] Mining {count} samples and training...")
        self.ml_predictor.generate_training_data(count)
        acc = self.ml_predictor.train()
        print(f"\n  [OK] Test accuracy: {acc:.2%}")
        if self.ml_predictor.cv_scores:
            print(f"  [CV] {len(self.ml_predictor.cv_scores)} folds: "
                  + ", ".join(f"{s:.2%}" for s in self.ml_predictor.cv_scores))
        if self.ml_predictor.save_model():
            print(f"  [OK] Model saved in {ML_MODEL_PATH}")

    # ==================================================================
    # Export
    # ==================================================================
    def _export(self, fmt: str):
        """Return an export handler for the given format."""
        def handler() -> None:
            if not self.identities:
                print("\n  [INFO] No data to export")
                return
            name = input("  File name (default auto): ").strip() or None
            method = getattr(self.exporter, f"to_{fmt}")
            filepath = method(self.identities, name)
            if filepath:
                print(f"\n  [OK] Exported to: {filepath}")
            else:
                print("\n  [ERROR] Export failed")
        return handler

    def _show_report(self) -> None:
        """Show the statistical report (same as option 7)."""
        self._analyze()

    # ==================================================================
    # Security
    # ==================================================================
    def _mask_identity(self) -> None:
        """Mask and show a selected identity."""
        if not self.identities:
            print("\n  [INFO] No identities")
            return
        idx = self._input_int(
            f"  Identity to mask (1-{len(self.identities)}): ",
            1, 1, len(self.identities))
        masked = self.crypto.mask_sensitive_data(self.identities[idx - 1])
        print("\n  MASKED IDENTITY")
        print("=" * 78)
        print(json.dumps(masked, indent=2, ensure_ascii=False))

    def _encrypt_data(self) -> None:
        """Encrypt in-memory data to a .bin file."""
        if not self.identities:
            print("\n  [INFO] No data to encrypt")
            return
        filename = input("  Output file (default encrypted_data.bin): "
                         ).strip() or "encrypted_data.bin"
        target = DATA_DIR / filename
        payload = {
            "identities": self.identities,
            "families": self.families,
            "communities": self.communities,
            "encrypted_at": datetime.now().isoformat(),
        }
        target.write_bytes(self.crypto.encrypt(payload))
        logger.info("Data encrypted to %s", target)
        print(f"\n  [OK] Data encrypted to: {target}")

    def _decrypt_data(self) -> None:
        """Decrypt a .bin file and load its contents."""
        filename = input("  File to decrypt: ").strip()
        if not filename:
            return
        target = Path(filename)
        if not target.exists():
            target = DATA_DIR / filename
        if not target.exists():
            print("\n  [ERROR] File not found")
            return
        try:
            data = self.crypto.decrypt(target.read_bytes())
        except Exception as exc:  # noqa: BLE001
            logger.error("Failed to decrypt %s: %s", target, exc)
            print(f"\n  [ERROR] Could not decrypt: {exc}")
            return

        if isinstance(data, dict):
            self._add_identities(data.get("identities", []))
            self.synthworld.worlds.extend(data.get("families", []))
            self.synthworld.worlds.extend(data.get("communities", []))
            self._sync_worlds()
        print(f"\n  [OK] Data decrypted and loaded: "
              f"{len(self.identities)} identities, "
              f"{len(self.families)} families, "
              f"{len(self.communities)} communities")

    # ==================================================================
    # State
    # ==================================================================
    def _save_state(self, filename: str | None = None) -> bool:
        """Save the state (identities, families, communities) to JSON."""
        filepath = Path(filename) if filename else self.state_file
        self._sync_worlds()
        state = {
            "identities": self.identities,
            "families": self.families,
            "communities": self.communities,
            "saved_at": datetime.now().isoformat(),
        }
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=2, ensure_ascii=False)
            logger.info("State saved to %s", filepath)
            print(f"\n  [OK] State saved to: {filepath}")
            return True
        except Exception as exc:  # noqa: BLE001
            logger.error("Failed to save state: %s", exc)
            print(f"\n  [ERROR] Failed to save state: {exc}")
            return False

    def _load_state(self, verbose: bool = True) -> bool:
        """Load the saved state from a JSON file."""
        filepath = self.state_file
        if not filepath.exists():
            if verbose:
                print(f"\n  [INFO] No saved state in {filepath}")
            return False
        try:
            with open(filepath, encoding="utf-8") as f:
                state = json.load(f)
            self.identities = state.get("identities", [])
            self.synthworld.worlds = (
                state.get("families", []) + state.get("communities", []))
            self._sync_worlds()
            if verbose:
                print(f"\n  [OK] State loaded: {len(self.identities)} "
                      f"identities, {len(self.families)} families, "
                      f"{len(self.communities)} communities")
            logger.info("State loaded from %s", filepath)
            return True
        except Exception as exc:  # noqa: BLE001
            logger.error("Failed to load state: %s", exc)
            if verbose:
                print(f"\n  [ERROR] Failed to load state: {exc}")
            return False

    def _clear_all(self) -> None:
        """Wipe all in-memory data."""
        confirm = input("  Wipe all identities, families and communities? "
                        "(y/N): ").strip().lower()
        if confirm == "y":
            self.identities.clear()
            self.families.clear()
            self.communities.clear()
            self.synthworld.reset()
            logger.info("In-memory data wiped")
            print("\n  [OK] All data has been wiped")

    def _ensure_utf8(self) -> None:
        """Allow box-drawing glyphs even when stdout is not a console."""
        if hasattr(sys.stdout, "reconfigure"):
            try:
                sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            except Exception:  # noqa: BLE001 - cosmetic only
                pass


def main() -> None:
    """Entry point of the console."""
    try:
        boot_sequence()
        console = ResearchConsole()
        console.run()
    except KeyboardInterrupt:
        print("\n\n  [EXIT] Interrupted")
    except EOFError:
        print("\n  [EXIT] End of input")
    except Exception as exc:
        logger.exception("Fatal error")
        print(f"\n  [ERROR] {exc}")
        try:
            input("\n  Press Enter to exit...")
        except EOFError:
            pass


if __name__ == "__main__":
    main()
