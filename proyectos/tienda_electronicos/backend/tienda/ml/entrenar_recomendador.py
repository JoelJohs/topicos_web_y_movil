"""Entrena el recomendador de garantía y guarda garantia_model.joblib.

Features:
  precio           (500 a 38000 MXN)
  categoria        0=Portátil/Móvil, 1=Pantalla/Línea Blanca, 2=Periférico/Accesorio
  uso              0=Oficina/Fijo, 1=Movilidad Alta/Calle, 2=Familiar/Niños
  historial        compras previas del cliente (0 a 15)
  reacondicionado  0=Nuevo, 1=Reacondicionado

Clases: GARANTIA_BASICA | EXTENDIDA | TOTAL_DANOS_ROBO

Uso:  python tienda/ml/entrenar_recomendador.py
"""
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent
np.random.seed(42)
n_samples = 2000

precios = np.random.uniform(500, 38000, n_samples)
categorias = np.random.choice([0, 1, 2], n_samples, p=[0.45, 0.30, 0.25])
usos = np.random.choice([0, 1, 2], n_samples, p=[0.40, 0.35, 0.25])
historial = np.random.poisson(lam=3, size=n_samples)
reacondicionado = np.random.choice([0, 1], n_samples, p=[0.85, 0.15])

clases = []
for p, c, u in zip(precios, categorias, usos):
    if p > 25000 or (u == 2 and p > 8000):
        clases.append("TOTAL_DANOS_ROBO")
    elif p > 4500 or c == 1:
        clases.append("EXTENDIDA")
    else:
        clases.append("GARANTIA_BASICA")

X = np.column_stack([precios, categorias, usos, historial, reacondicionado])
y = np.array(clases)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

pipeline = Pipeline(
    [
        ("scaler", StandardScaler()),
        ("clf", RandomForestClassifier(n_estimators=80, max_depth=8, random_state=42)),
    ]
)

pipeline.fit(X_train, y_train)
print(f"Exactitud en test: {round(pipeline.score(X_test, y_test), 4)}")

modelo_path = ROOT / "garantia_model.joblib"
joblib.dump(pipeline, modelo_path)
print(f"Modelo guardado en: {modelo_path}")
