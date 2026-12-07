"""Motor de recomendación de garantía: mini-LLM local (RoBERTuito) + reglas de negocio.

Usa `ml/modelo_recomendador_llm/` cuando existe y el entorno tiene PyTorch +
Transformers; de lo contrario cae automáticamente a `ml/garantia_model.joblib`.

Patrones aplicados:
- Singleton (Lazy Initialization): carga el modelo una sola vez en RAM.
- Service Layer + Policy: `EvaluadorGarantiaService` separa la inferencia
  y las políticas comerciales de las vistas HTTP.
"""
from pathlib import Path

import joblib
import numpy as np

from .reglas import aplicar_reglas

ML_DIR = Path(__file__).resolve().parent / "ml"
LLM_PATH = ML_DIR / "modelo_recomendador_llm"
MODEL_PATH = ML_DIR / "garantia_model.joblib"

CATEGORIAS = {
    0: "Portátil o Móvil",
    1: "Pantalla o Línea Blanca",
    2: "Periférico o Accesorio",
}
USOS = {
    0: "Oficina o Fijo",
    1: "Movilidad Alta en Calle",
    2: "Familiar con Niños",
}

_modelo_cache = None
_llm_cache = None
_motor_cache = None


def describir_caso(
    precio: float, categoria: int, uso: int, historial: int, reacondicionado: int
) -> str:
    """Serializa las características del producto a texto español para el mini-LLM."""
    cat = CATEGORIAS.get(categoria, f"Categoría {categoria}")
    uso_txt = USOS.get(uso, f"Uso {uso}")
    estado = "Reacondicionado" if reacondicionado == 1 else "Nuevo"
    miles = int(precio // 1000)
    return (
        f"Categoría: {cat}. Precio: ${int(round(precio))} MXN ({miles} mil pesos). "
        f"Uso: {uso_txt}. Historial: {historial} compras. Estado: {estado}."
    )


def _cargar_llm():
    global _llm_cache
    if _llm_cache is not None:
        return _llm_cache
    if not (LLM_PATH / "config.json").exists():
        return None
    try:
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
    except ImportError:
        return None
    tokenizer = AutoTokenizer.from_pretrained(LLM_PATH)
    modelo = AutoModelForSequenceClassification.from_pretrained(LLM_PATH)
    modelo.eval()
    _llm_cache = (torch, tokenizer, modelo)
    return _llm_cache


def obtener_modelo():
    """Carga perezosa del fallback RandomForest (.joblib)."""
    global _modelo_cache
    if _modelo_cache is None:
        _modelo_cache = joblib.load(MODEL_PATH)
    return _modelo_cache


def motor_activo() -> str:
    """Indica qué motor está activo (precarga el LLM si está disponible)."""
    global _motor_cache
    if _motor_cache is None:
        _motor_cache = (
            "transformer (robertuito)" if _cargar_llm() is not None else "random_forest (fallback)"
        )
    return _motor_cache


def _predecir(precio: float, categoria: int, uso: int, historial: int, reacondicionado: int):
    llm = _cargar_llm()
    if llm is not None:
        torch, tokenizer, modelo = llm
        texto = describir_caso(precio, categoria, uso, historial, reacondicionado)
        entradas = tokenizer(texto, truncation=True, max_length=48, return_tensors="pt")
        with torch.no_grad():
            probs = torch.softmax(modelo(**entradas).logits[0], dim=-1).tolist()
        clases = [modelo.config.id2label[i] for i in range(modelo.config.num_labels)]
        return clases, probs

    modelo = obtener_modelo()
    X = np.array([[precio, categoria, uso, historial, reacondicionado]])
    return [str(c) for c in modelo.classes_], [float(p) for p in modelo.predict_proba(X)[0]]


class EvaluadorGarantiaService:
    """Evalúa el nivel de cobertura de garantía para un equipo.

    Consulta el mini-LLM afinado (o el RandomForest de respaldo) y luego aplica
    las 3 reglas de negocio que pueden corregir la decisión del modelo.
    """

    @staticmethod
    def evaluar(
        precio: float, categoria: int, uso: int, historial: int, reacondicionado: int
    ) -> dict:
        clases, probabilidades = _predecir(precio, categoria, uso, historial, reacondicionado)
        prediccion_base = clases[int(np.argmax(probabilidades))]

        ranking = [
            {"clase": cls, "probabilidad": round(float(prob), 4)}
            for cls, prob in sorted(
                zip(clases, probabilidades), key=lambda item: item[1], reverse=True
            )
        ]
        confianza = round(float(max(probabilidades)), 4)

        decision_final, motivos = aplicar_reglas(
            prediccion_base,
            precio=precio,
            uso=uso,
            historial=historial,
            reacondicionado=reacondicionado,
        )

        return {
            "sugerencia_modelo": prediccion_base,
            "clase_recomendada": decision_final,
            "confianza": confianza,
            "corregido": decision_final != prediccion_base,
            "motivos_reglas": motivos,
            "ranking": ranking,
        }
