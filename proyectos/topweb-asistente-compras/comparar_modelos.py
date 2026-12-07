"""Compara el baseline TF-IDF contra el transformer fine-tuneado.

Uso:
    python comparar_modelos.py

Misma división de datos para ambos (test_size=0.25, random_state=42,
stratify) y además una evaluación aparte sobre frases que NINGUNO de los dos
vió al entrenar (`eval_generalizacion.csv`): sinónimos, erratas y mensajes
compuestos.
"""
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split

from transformer_asistente import ClasificadorTransformer

ROOT = Path(__file__).resolve().parent


def mismo_split():
    datos = pd.read_csv(ROOT / "preguntas_comprador.csv")
    X_train, X_test, y_train, y_test = train_test_split(
        datos["texto"],
        datos["intencion"],
        test_size=0.25,
        random_state=42,
        stratify=datos["intencion"],
    )
    return datos, list(X_test), list(y_test)


def main():
    datos, X_test, y_test = mismo_split()

    tfidf = joblib.load(ROOT / "modelo_asistente.joblib")
    bert = ClasificadorTransformer()

    print("=" * 72)
    print("1) HOLDOUT (mismo corte para los dos modelos)")
    print("=" * 72)
    pred_tfidf = list(tfidf.predict(X_test))
    acc_tfidf = accuracy_score(y_test, pred_tfidf)
    print(f"TF-IDF + LogisticRegression : {acc_tfidf:.3f}")

    if bert.disponible:
        pred_bert = list(bert.predict(X_test))
        acc_bert = accuracy_score(y_test, pred_bert)
        print(f"RoBERTuito fine-tuneado    : {acc_bert:.3f}")
        print(f"\nGanador en holdout: "
              f"{'transformer' if acc_bert > acc_tfidf else 'TF-IDF'} "
              f"({abs(acc_bert - acc_tfidf):.3f} de diferencia)")
        print("\nReporte del transformer:")
        print(classification_report(y_test, pred_bert, zero_division=0))
    else:
        print("Transformer no entrenado (python entrenar_transformer.py)")

    print("=" * 72)
    print("2) GENERALIZACIÓN — frases fuera del corpus (16 casos)")
    print("=" * 72)
    eval_df = pd.read_csv(ROOT / "eval_generalizacion.csv")

    # Control de fugas: ninguna frase de evaluación puede estar en el entrenamiento.
    entrenamiento = set(datos["texto"])
    fugas = [t for t in eval_df["texto"] if t in entrenamiento]
    print(f"Fugas detectadas (debe ser 0): {len(fugas)}")
    if fugas:
        print("  ⚠", fugas)

    pred_tfidf_eval = list(tfidf.predict(list(eval_df["texto"])))
    pred_bert_eval = list(bert.predict(list(eval_df["texto"]))) if bert.disponible else [None] * len(eval_df)

    aciertos_tfidf = aciertos_bert = 0
    print(f"\n{'caso':40} {'real':18} {'TF-IDF':18} transformer")
    print("-" * 96)
    for texto, real, p_t, p_b in zip(
        eval_df["texto"], eval_df["intencion"], pred_tfidf_eval, pred_bert_eval
    ):
        ok_t = "✓" if p_t == real else "✗"
        aciertos_tfidf += p_t == real
        fila = f"{texto[:38]:40} {real:18} {p_t + ' ' + ok_t:18}"
        if p_b is not None:
            ok_b = "✓" if p_b == real else "✗"
            aciertos_bert += p_b == real
            fila += f"{p_b} {ok_b}"
        print(fila)

    n = len(eval_df)
    print("-" * 96)
    print(f"TF-IDF      : {aciertos_tfidf}/{n} = {aciertos_tfidf / n:.0%}")
    if bert.disponible:
        print(f"Transformer : {aciertos_bert}/{n} = {aciertos_bert / n:.0%}")


if __name__ == "__main__":
    main()
