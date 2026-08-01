"""Package of modules for the OSINT Persona Research Console.

Exposes the main classes for programmatic use::

    from modules.generator import IdentityGenerator
    from modules.synthworld import SynthWorld
    from modules.ml_predictor import MLPredictor
    from modules.crypto import CryptoManager
    from modules.exporter import Exporter
"""

from .boot import boot_sequence, enable_vt
from .crypto import CryptoManager
from .exporter import Exporter
from .generator import IdentityGenerator
from .ml_predictor import MLPredictor
from .synthworld import SynthWorld

__all__ = [
    "CryptoManager",
    "Exporter",
    "IdentityGenerator",
    "MLPredictor",
    "SynthWorld",
    "boot_sequence",
    "enable_vt",
]

__version__ = "4.0.0"
