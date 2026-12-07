import csv
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parent
with (ROOT / "preguntas_comprador.csv").open(encoding="utf-8", newline="") as f:
    filas = list(csv.DictReader(f))

textos = [fila["texto"] for fila in filas]
intenciones = [fila["intencion"] for fila in filas]

X_train, X_test, y_train, y_test = train_test_split(
    textos,
    intenciones,
    test_size=0.25,
    random_state=42,
    stratify=intenciones,
)

pipe = Pipeline([
    ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1)),
    ("clf", LogisticRegression(max_iter=1500, C=1.0)),
])

pipe.fit(X_train, y_train)

print(f"Exactitud global: {round(pipe.score(X_test, y_test), 3)}")
print("\nReporte por intención:")
print(classification_report(y_test, pipe.predict(X_test), zero_division=0))

salida = ROOT / "modelo_asistente.joblib"
joblib.dump(pipe, salida)
print(f"Modelo guardado exitosamente en: {salida}")
