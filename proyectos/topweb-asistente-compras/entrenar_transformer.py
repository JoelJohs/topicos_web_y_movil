"""Fine-tune de un BERT en español sobre el corpus del asistente.

Uso:
    python entrenar_transformer.py                 # valores por defecto
    python entrenar_transformer.py --epocas 3 --batch 16

Usa el MISMO split estratificado que `entrenar_asistente.py`
(test_size=0.25, random_state=42, stratify) para que el holdout del
transformer y el del TF-IDF sean el mismo corte y la comparación sea justa.

Entrena a mano (sin `Trainer`) para no depender de los kwargs que cambian
entre versiones de transformers, y para que el bucle sea visible.
"""
import argparse
import math
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    get_linear_schedule_with_warmup,
)

ROOT = Path(__file__).resolve().parent
MODELO_BASE = "pysentimiento/robertuito-base-uncased"
SALIDA = ROOT / "modelo_transformer"


def sembrar(semilla: int = 42):
    random.seed(semilla)
    np.random.seed(semilla)
    torch.manual_seed(semilla)


def cargar_split():
    """El mismo corte que entrenar_asistente.py."""
    datos = pd.read_csv(ROOT / "preguntas_comprador.csv")
    X_train, X_test, y_train, y_test = train_test_split(
        datos["texto"],
        datos["intencion"],
        test_size=0.25,
        random_state=42,
        stratify=datos["intencion"],
    )
    etiquetas = sorted(datos["intencion"].unique())
    return list(X_train), list(X_test), list(y_train), list(y_test), etiquetas


def codificar(tokenizer, textos, max_len):
    return tokenizer(
        textos,
        padding=True,
        truncation=True,
        max_length=max_len,
        return_tensors="pt",
    )


def entrenar(modelo, optimizer, scheduler, entradas, etiquetas_idx, batch, epocas):
    n = entradas["input_ids"].shape[0]
    perdidas = []
    for epoca in range(1, epocas + 1):
        modelo.train()
        orden = torch.randperm(n)  # baraja cada época (con semilla fija)
        total, pasos = 0.0, 0
        for ini in orden.split(batch):
            idx = ini
            lote = {k: v[idx] for k, v in entradas.items()}
            y = etiquetas_idx[idx]
            optimizer.zero_grad()
            salida = modelo(**lote, labels=y)
            salida.loss.backward()
            torch.nn.utils.clip_grad_norm_(modelo.parameters(), 1.0)
            optimizer.step()
            scheduler.step()
            total += salida.loss.item()
            pasos += 1
        perdida = total / max(pasos, 1)
        perdidas.append(perdida)
        print(f"  época {epoca}/{epocas} — pérdida {perdida:.4f}")
    return perdidas


def evaluar(modelo, entradas, y_verdadero, etiquetas, batch):
    modelo.eval()
    preds = []
    n = entradas["input_ids"].shape[0]
    with torch.no_grad():
        for ini in range(0, n, batch):
            lote = {k: v[ini : ini + batch] for k, v in entradas.items()}
            logits = modelo(**lote).logits
            preds.extend(logits.argmax(-1).tolist())
    y_pred = [etiquetas[p] for p in preds]
    return y_pred, accuracy_score(y_verdadero, y_pred)


def main():
    # Sin esto, al redirigir el stdout a un archivo Python lo memoriza en bloque
    # y el log se ve "congelado" aunque el entrenamiento avance bien.
    sys.stdout.reconfigure(line_buffering=True)

    ap = argparse.ArgumentParser(description="Fine-tune de BERT en español")
    ap.add_argument("--modelo", default=MODELO_BASE, help="modelo base de HuggingFace")
    ap.add_argument("--epocas", type=int, default=4)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--max-len", type=int, default=64)
    ap.add_argument("--salida", default=str(SALIDA))
    args = ap.parse_args()

    sembrar(42)
    salida = Path(args.salida)
    print(f"Modelo base: {args.modelo}")
    print(f"Salida:     {salida}\n")

    X_train, X_test, y_train, y_test, etiquetas = cargar_split()
    print(f"Train {len(X_train)} / Test {len(X_test)} | {len(etiquetas)} intenciones")

    t0 = time.time()
    tokenizer = AutoTokenizer.from_pretrained(args.modelo)
    id2label = {i: e for i, e in enumerate(etiquetas)}
    label2id = {e: i for i, e in id2label.items()}
    modelo = AutoModelForSequenceClassification.from_pretrained(
        args.modelo,
        num_labels=len(etiquetas),
        id2label=id2label,
        label2id=label2id,
    )
    print(f"Descarga/carga: {time.time() - t0:.1f}s | "
          f"{sum(p.numel() for p in modelo.parameters()) / 1e6:.1f}M parámetros\n")

    entradas_train = codificar(tokenizer, X_train, args.max_len)
    entradas_test = codificar(tokenizer, X_test, args.max_len)
    y_train_idx = torch.tensor([label2id[y] for y in y_train])

    optimizer = torch.optim.AdamW(modelo.parameters(), lr=args.lr, weight_decay=0.01)
    pasos_totales = args.epocas * math.ceil(len(X_train) / args.batch)
    scheduler = get_linear_schedule_with_warmup(
        optimizer,
        num_warmup_steps=int(0.1 * pasos_totales),
        num_training_steps=pasos_totales,
    )

    print(f"Entrenando: {pasos_totales} pasos, batch {args.batch}, lr {args.lr}")
    t0 = time.time()
    entrenar(modelo, optimizer, scheduler, entradas_train, y_train_idx,
             args.batch, args.epocas)
    tiempo = time.time() - t0
    print(f"Tiempo de entrenamiento: {tiempo / 60:.1f} min\n")

    y_pred, acc = evaluar(modelo, entradas_test, y_test, etiquetas, args.batch)
    print(f"Exactitud holdout (mismo corte que el TF-IDF): {acc:.3f}")
    print("\nReporte por intención:")
    print(classification_report(y_test, y_pred, zero_division=0))

    salida.mkdir(parents=True, exist_ok=True)
    modelo.save_pretrained(salida)
    tokenizer.save_pretrained(salida)
    (salida / "etiquetas.txt").write_text("\n".join(etiquetas), encoding="utf-8")
    print(f"Modelo guardado en: {salida}")


if __name__ == "__main__":
    main()
