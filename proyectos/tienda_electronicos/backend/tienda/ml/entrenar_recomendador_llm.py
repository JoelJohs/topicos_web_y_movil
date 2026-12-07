"""Fine-tune de un mini-LLM en español (RoBERTuito) para el recomendador de garantía.

Convierte las características del producto en una descripción en español y
afina `pysentimiento/robertuito-base-uncased` para predecir las 3 clases:
    GARANTIA_BASICA | EXTENDIDA | TOTAL_DANOS_ROBO

Guarda el modelo en `tienda/ml/modelo_recomendador_llm/`.

Uso (con el venv que tiene torch + transformers):
    ../../topweb-asistente-compras/.venv/bin/python tienda/ml/entrenar_recomendador_llm.py
"""
import argparse
import math
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    get_linear_schedule_with_warmup,
)

ROOT = Path(__file__).resolve().parent
BACKEND_DIR = ROOT.parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from tienda.services import describir_caso  # noqa: E402

MODELO_BASE = "pysentimiento/robertuito-base-uncased"
SALIDA = ROOT / "modelo_recomendador_llm"
ETIQUETAS = ["EXTENDIDA", "GARANTIA_BASICA", "TOTAL_DANOS_ROBO"]


def sembrar(semilla: int = 42):
    random.seed(semilla)
    np.random.seed(semilla)
    torch.manual_seed(semilla)


def generar_dataset(n_samples: int = 600):
    """Dataset balanceado (mismo dominio que entrenar_recomendador.py) en texto español."""
    por_clase = n_samples // 3
    cubetas = {e: [] for e in ETIQUETAS}
    while any(len(v) < por_clase for v in cubetas.values()):
        p = float(np.random.uniform(500, 38000))
        c = int(np.random.choice([0, 1, 2], p=[0.45, 0.30, 0.25]))
        u = int(np.random.choice([0, 1, 2], p=[0.40, 0.35, 0.25]))
        h = int(np.random.poisson(lam=3))
        r = int(np.random.choice([0, 1], p=[0.85, 0.15]))
        if p > 25000 or (u == 2 and p > 8000):
            clase = "TOTAL_DANOS_ROBO"
        elif p > 4500 or c == 1:
            clase = "EXTENDIDA"
        else:
            clase = "GARANTIA_BASICA"
        if len(cubetas[clase]) < por_clase:
            cubetas[clase].append(describir_caso(p, c, u, h, r))

    textos, clases = [], []
    for clase, items in cubetas.items():
        textos.extend(items)
        clases.extend([clase] * len(items))

    return train_test_split(
        textos, clases, test_size=0.2, random_state=42, stratify=clases
    )


def codificar(tokenizer, textos, max_len: int):
    return tokenizer(
        textos, padding=True, truncation=True, max_length=max_len, return_tensors="pt"
    )


def main():
    sys.stdout.reconfigure(line_buffering=True)

    ap = argparse.ArgumentParser(description="Fine-tune mini-LLM recomendador de garantías")
    ap.add_argument("--modelo", default=MODELO_BASE)
    ap.add_argument("--muestras", type=int, default=600)
    ap.add_argument("--epocas", type=int, default=4)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--max-len", type=int, default=48)
    ap.add_argument("--capas-entrenables", type=int, default=2)
    ap.add_argument("--salida", default=str(SALIDA))
    args = ap.parse_args()

    sembrar(42)
    X_train, X_test, y_train, y_test = generar_dataset(args.muestras)
    print(f"Modelo base: {args.modelo}")
    print(f"Train {len(X_train)} / Test {len(X_test)} | ejemplo: {X_train[0]}\n")

    id2label = {i: e for i, e in enumerate(ETIQUETAS)}
    label2id = {e: i for i, e in id2label.items()}

    t0 = time.time()
    tokenizer = AutoTokenizer.from_pretrained(args.modelo)
    modelo = AutoModelForSequenceClassification.from_pretrained(
        args.modelo,
        num_labels=len(ETIQUETAS),
        id2label=id2label,
        label2id=label2id,
        ignore_mismatched_sizes=True,
    )
    # Congela embeddings y capas bajas para entrenar rápido en CPU sin perder calidad.
    capas = modelo.roberta.encoder.layer
    congelar_hasta = max(0, len(capas) - args.capas_entrenables)
    for p in modelo.roberta.embeddings.parameters():
        p.requires_grad = False
    for capa in capas[:congelar_hasta]:
        for p in capa.parameters():
            p.requires_grad = False

    entrenables = [p for p in modelo.parameters() if p.requires_grad]
    print(
        f"Carga: {time.time() - t0:.1f}s | "
        f"{sum(p.numel() for p in modelo.parameters()) / 1e6:.1f}M total / "
        f"{sum(p.numel() for p in entrenables) / 1e6:.1f}M entrenables"
    )

    ent_train = codificar(tokenizer, X_train, args.max_len)
    ent_test = codificar(tokenizer, X_test, args.max_len)
    y_train_idx = torch.tensor([label2id[y] for y in y_train])

    optimizer = torch.optim.AdamW(entrenables, lr=args.lr, weight_decay=0.01)
    pasos_totales = args.epocas * math.ceil(len(X_train) / args.batch)
    scheduler = get_linear_schedule_with_warmup(
        optimizer, num_warmup_steps=int(0.1 * pasos_totales), num_training_steps=pasos_totales
    )

    t0 = time.time()
    n = ent_train["input_ids"].shape[0]
    for epoca in range(1, args.epocas + 1):
        modelo.train()
        total, pasos = 0.0, 0
        for idx in torch.randperm(n).split(args.batch):
            lote = {k: v[idx] for k, v in ent_train.items()}
            optimizer.zero_grad()
            out = modelo(**lote, labels=y_train_idx[idx])
            out.loss.backward()
            torch.nn.utils.clip_grad_norm_(modelo.parameters(), 1.0)
            optimizer.step()
            scheduler.step()
            total += out.loss.item()
            pasos += 1
        print(f"  época {epoca}/{args.epocas} — pérdida {total / max(pasos, 1):.4f}")

    print(f"Tiempo de entrenamiento: {(time.time() - t0) / 60:.1f} min\n")

    modelo.eval()
    preds = []
    with torch.no_grad():
        for ini in range(0, len(X_test), args.batch):
            lote = {k: v[ini : ini + args.batch] for k, v in ent_test.items()}
            preds.extend(modelo(**lote).logits.argmax(-1).tolist())
    y_pred = [ETIQUETAS[p] for p in preds]
    print(f"Exactitud en test: {accuracy_score(y_test, y_pred):.4f}")
    print(classification_report(y_test, y_pred, zero_division=0))

    salida = Path(args.salida)
    salida.mkdir(parents=True, exist_ok=True)
    modelo.save_pretrained(salida)
    tokenizer.save_pretrained(salida)
    print(f"Modelo guardado en: {salida}")


if __name__ == "__main__":
    main()
