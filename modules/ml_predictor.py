"""Modelo de Machine Learning para predicción de país.

Entrena un Random Forest con datos sintéticos para predecir el país de
origen de una identidad a partir de sus atributos.

MEJORAS frente a la versión original:
  * Validación cruzada estratificada (``cross_val_score`` con
    StratifiedKFold) para estimar la precisión de forma robusta.
  * Hiperparámetros del bosque ajustados (``max_depth``, ``min_samples_leaf``,
    ``n_jobs``) para reducir sobreajuste y acelerar el entrenamiento.
  * Confianza real con ``predict_proba`` (ya no es un valor aleatorio).
  * Persistencia del modelo + encoders + columnas en un único archivo
    con ``joblib`` (carga sin configuración adicional).
  * Codificación tolerante a categorías desconocidas.
"""

from __future__ import annotations

import logging
import os
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.preprocessing import LabelEncoder

from config import ML_CV_FOLDS, ML_DEFAULT_SAMPLES, ML_MODEL_PATH, ML_RANDOM_STATE

logger = logging.getLogger(__name__)

#: Perfil típico de cada país: longitud de nombre, frecuencia de apellido
#: doble y primera cifra del teléfono móvil.
COUNTRY_FEATURES: dict[str, dict[str, Any]] = {
    "ES": {"name_length": (4, 8), "last_name_freq": 0.8, "phone": "67"},
    "CO": {"name_length": (4, 7), "last_name_freq": 0.7, "phone": "3"},
    "MX": {"name_length": (4, 8), "last_name_freq": 0.75, "phone": "123"},
    "AR": {"name_length": (4, 7), "last_name_freq": 0.7, "phone": "11"},
    "CL": {"name_length": (4, 7), "last_name_freq": 0.65, "phone": "9"},
    "PE": {"name_length": (4, 8), "last_name_freq": 0.65, "phone": "9"},
    "US": {"name_length": (4, 9), "last_name_freq": 0.6, "phone": "2345678"},
    "UK": {"name_length": (4, 8), "last_name_freq": 0.65, "phone": "7"},
    "FR": {"name_length": (4, 8), "last_name_freq": 0.7, "phone": "67"},
    "DE": {"name_length": (4, 8), "last_name_freq": 0.75, "phone": "15"},
    "IT": {"name_length": (4, 8), "last_name_freq": 0.7, "phone": "3"},
    "BR": {"name_length": (4, 9), "last_name_freq": 0.7, "phone": "11"},
    "JP": {"name_length": (4, 9), "last_name_freq": 0.5, "phone": "9"},
    "CN": {"name_length": (3, 7), "last_name_freq": 0.4, "phone": "13"},
    "IN": {"name_length": (4, 8), "last_name_freq": 0.6, "phone": "6789"},
}

#: Columnas de características (numéricas + categóricas)
FEATURE_COLS: list[str] = ["id_length", "name_length", "last_name_proxy", "age",
                           "gender", "email_domain", "card_type",
                           "phone_prefix", "phone_length"]
CATEGORICAL_COLS: list[str] = ["gender", "email_domain", "card_type",
                               "phone_prefix"]
_NUMERIC_COLS: list[str] = ["id_length", "name_length", "last_name_proxy",
                            "age", "phone_length"]


class MLPredictor:
    """Clasificador Random Forest para predecir país de una identidad.

    Args:
        model_path: carpeta donde guardar/cargar el modelo. Por defecto
            usa ``config.ML_MODEL_PATH``.
    """

    def __init__(self, model_path: os.PathLike | None = None) -> None:
        self.model_path = os.fspath(model_path) if model_path else str(ML_MODEL_PATH)
        self.model: RandomForestClassifier | None = None
        self.label_encoders: dict[str, LabelEncoder] = {}
        self.target_encoder: LabelEncoder | None = None
        self.feature_cols: list[str] = FEATURE_COLS
        self.categorical_cols: list[str] = CATEGORICAL_COLS
        self.is_trained: bool = False
        self.train_data: list[dict[str, Any]] = []
        self.accuracy: float = 0.0
        self.cv_scores: list[float] = []

    # ------------------------------------------------------------------
    # Datos de entrenamiento
    # ------------------------------------------------------------------
    def generate_training_data(
        self, count: int = ML_DEFAULT_SAMPLES
    ) -> list[dict[str, Any]]:
        """Genera ``count`` registros de entrenamiento usando identidades reales.

        Las muestras se crean con :class:`IdentityGenerator` y se extraen
        las características con el mismo pipeline de predicción, lo que
        garantiza consistencia entre entrenamiento y predicción (y una
        precisión realista y estable).
        """
        from modules.generator import IdentityGenerator  # import local (lazy)

        countries = list(COUNTRY_FEATURES)
        per_country = max(1, count // len(countries))
        generator = IdentityGenerator()
        data: list[dict[str, Any]] = []

        for country in countries:
            for _ in range(per_country):
                identity = generator.generate(country)
                features = self._extract_features(identity)
                features["country"] = country
                data.append(features)
        self.train_data = data
        return data

    # ------------------------------------------------------------------
    # Entrenamiento (con validación cruzada)
    # ------------------------------------------------------------------
    def train(self, use_cv: bool = True) -> float:
        """Entrena el Random Forest y devuelve la precisión en test.

        Si ``use_cv`` es ``True``, primero estima la precisión con
        validación cruzada estratificada (``ML_CV_FOLDS`` particiones).

        Returns:
            Precisión sobre el conjunto de test (0.0-1.0).
        """
        if not self.train_data:
            self.generate_training_data()

        df = pd.DataFrame(self.train_data)
        self._fit_encoders(df)

        X = df[self.feature_cols]
        y_encoded = self.target_encoder.transform(df["country"])  # type: ignore[union-attr]

        # Estimación robusta con validación cruzada
        if use_cv:
            cv = StratifiedKFold(n_splits=ML_CV_FOLDS, shuffle=True,
                                 random_state=ML_RANDOM_STATE)
            clf = self._build_classifier()
            scores = cross_val_score(clf, X, y_encoded, cv=cv,
                                     n_jobs=-1, scoring="accuracy")
            self.cv_scores = [float(s) for s in scores]
            logger.info("CV accuracy: %.4f (+/- %.4f)",
                        np.mean(scores), np.std(scores))

        X_train, X_test, y_train, y_test = train_test_split(
            X, y_encoded, test_size=0.2, random_state=ML_RANDOM_STATE)

        self.model = self._build_classifier()
        self.model.fit(X_train, y_train)

        y_pred = self.model.predict(X_test)
        self.accuracy = float(accuracy_score(y_test, y_pred))
        self.is_trained = True
        logger.info("Modelo entrenado. Precisión test: %.2f%%",
                    self.accuracy * 100)
        return self.accuracy

    def _build_classifier(self) -> RandomForestClassifier:
        """Crea el clasificador con hiperparámetros optimizados."""
        return RandomForestClassifier(
            n_estimators=150,
            max_depth=10,
            min_samples_leaf=2,
            n_jobs=-1,
            random_state=ML_RANDOM_STATE,
        )

    def _fit_encoders(self, df: pd.DataFrame) -> None:
        """Ajusta los encoders a las categorías presentes en ``df``."""
        for col in self.categorical_cols:
            le = LabelEncoder()
            le.fit(df[col])
            self.label_encoders[col] = le
            df[col] = le.transform(df[col])
        self.target_encoder = LabelEncoder()
        self.target_encoder.fit(df["country"])

    # ------------------------------------------------------------------
    # Predicción
    # ------------------------------------------------------------------
    @staticmethod
    def _safe_encode(encoder: LabelEncoder, value: Any) -> int:
        """Codifica un valor; si es desconocido usa un código fuera de rango."""
        try:
            return int(encoder.transform([value])[0])
        except ValueError:
            return len(encoder.classes_)

    def _encode_features(self, features: dict[str, Any]) -> dict[str, Any]:
        """Devuelve una copia de ``features`` con las categóricas codificadas."""
        encoded = dict(features)
        for col in self.categorical_cols:
            le = self.label_encoders.get(col)
            if le is None or col not in encoded:
                encoded[col] = 0
            else:
                encoded[col] = self._safe_encode(le, encoded[col])
        return encoded

    def predict_proba(self, features: dict[str, Any]) -> dict[str, float]:
        """Devuelve la distribución de probabilidad sobre los países."""
        if not self.is_trained:
            self.train()
        if self.model is None or self.target_encoder is None:
            raise RuntimeError("El modelo no está entrenado.")

        encoded = self._encode_features(features)
        X = pd.DataFrame([encoded], columns=self.feature_cols)[self.feature_cols]
        probs = self.model.predict_proba(X)[0]
        classes = self.target_encoder.classes_
        return {str(cls): float(prob) for cls, prob in zip(classes, probs,
                                                           strict=True)}

    def predict(self, features: dict[str, Any]) -> str:
        """Predice el país más probable para ``features``."""
        probs = self.predict_proba(features)
        return max(probs, key=probs.get)

    def predict_from_identity(self, identity: dict[str, Any]) -> dict[str, Any]:
        """Predice el país de una identidad y devuelve su confianza real."""
        features = self._extract_features(identity)
        probs = self.predict_proba(features)
        predicted = max(probs, key=probs.get)
        return {
            "predicted_country": predicted,
            "confidence": probs[predicted],
            "top3": sorted(probs.items(), key=lambda kv: kv[1],
                           reverse=True)[:3],
            "features": features,
        }

    def _extract_features(self, identity: dict[str, Any]) -> dict[str, Any]:
        """Extrae las características del modelo desde una identidad."""
        from config import COUNTRIES

        personal = identity["personal"]
        contact = identity["contact"]
        financial = identity.get("financial", {})
        code = personal["country_code"]
        national = self._national_phone_digits(contact["phone"], code, COUNTRIES)
        return {
            "id_length": len(personal["national_id"]),
            "name_length": len(personal["first_name"]),
            "last_name_proxy": self._last_name_proxy(personal["last_name"]),
            "age": personal["age"],
            "gender": personal["gender"],
            "email_domain": contact["email"].split("@")[1],
            "card_type": financial.get("type", "VISA"),
            "phone_prefix": national[0] if national else "0",
            "phone_length": len(national),
        }

    @staticmethod
    def _last_name_proxy(last_name: str) -> float:
        """Proxy realista: longitud del primer apellido (hispánicos largos)."""
        first_surname = last_name.split(" ")[0]
        return round(min(1.0, len(first_surname) / 7), 2)

    @staticmethod
    def _national_phone_digits(phone: str, country_code: str,
                               countries: dict[str, Any]) -> str:
        """Dígitos nacionales del teléfono (sin prefijo internacional)."""
        prefix = str(countries[country_code]["phone_prefix"]).lstrip("+")
        digits = "".join(ch for ch in phone if ch.isdigit())
        digits = digits.removeprefix(prefix)
        return digits

    # ------------------------------------------------------------------
    # Persistencia
    # ------------------------------------------------------------------
    def save_model(self, path: os.PathLike | None = None) -> bool:
        """Guarda modelo, encoders y configuración en ``path``/model.joblib."""
        if self.model is None:
            return False
        dest = os.fspath(path) if path else self.model_path
        os.makedirs(dest, exist_ok=True)
        bundle = {
            "model": self.model,
            "label_encoders": self.label_encoders,
            "target_encoder": self.target_encoder,
            "feature_cols": self.feature_cols,
            "categorical_cols": self.categorical_cols,
            "accuracy": self.accuracy,
            "cv_scores": self.cv_scores,
        }
        filepath = os.path.join(dest, "model.joblib")
        joblib.dump(bundle, filepath)
        logger.info("Modelo guardado en %s", filepath)
        return True

    def load_model(self, path: os.PathLike | None = None) -> bool:
        """Carga un modelo previamente guardado con :meth:`save_model`."""
        source = os.fspath(path) if path else self.model_path
        filepath = os.path.join(source, "model.joblib")
        if not os.path.exists(filepath):
            return False
        try:
            bundle = joblib.load(filepath)
            loaded_cols = bundle.get("feature_cols", [])
            if loaded_cols != FEATURE_COLS:
                # Modelo de una versión anterior: incompatibilidad de
                # características. Se descarta para forzar reentrenamiento.
                logger.warning(
                    "Modelo con columnas desactualizadas (%s != %s); "
                    "se reentrenará", loaded_cols, FEATURE_COLS)
                return False
            self.model = bundle["model"]
            self.label_encoders = bundle["label_encoders"]
            self.target_encoder = bundle["target_encoder"]
            self.feature_cols = loaded_cols
            self.categorical_cols = bundle.get("categorical_cols",
                                               CATEGORICAL_COLS)
            self.accuracy = bundle.get("accuracy", 0.0)
            self.cv_scores = bundle.get("cv_scores", [])
            self.is_trained = True
            logger.info("Modelo cargado desde %s", filepath)
            return True
        except Exception as exc:  # noqa: BLE001 - archivo corrupto/incompatible
            logger.error("No se pudo cargar el modelo: %s", exc)
            return False
