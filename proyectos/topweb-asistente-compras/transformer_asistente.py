"""Clasificador con el modelo transformer, con la misma interfaz que scikit-learn.

`predict([...])` recibe una lista de textos y devuelve una lista de etiquetas,
igual que el pipeline TF-IDF, así `asistente.responder()` sirve con cualquiera
de los dos sin cambiar su código.

    from transformer_asistente import ClasificadorTransformer
    responder("que cubre la garantia basica", modelo=ClasificadorTransformer())
"""
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
RUTA_MODELO = _ROOT / "modelo_transformer"


class ClasificadorTransformer:
    """Carga modelo_transformer/ de forma perezosa y expone .predict()."""

    def __init__(self, ruta=RUTA_MODELO, max_len=64, batch=32):
        self.ruta = Path(ruta)
        self.max_len = max_len
        self.batch = batch
        self._modelo = None
        self._tokenizer = None
        self._torch = None

    @property
    def disponible(self) -> bool:
        return (self.ruta / "config.json").exists()

    def _cargar(self):
        if self._modelo is None:
            if not self.disponible:
                raise FileNotFoundError(
                    f"No existe {self.ruta}. Ejecuta primero: python entrenar_transformer.py"
                )
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer

            self._torch = torch
            self._tokenizer = AutoTokenizer.from_pretrained(self.ruta)
            self._modelo = AutoModelForSequenceClassification.from_pretrained(self.ruta)
            self._modelo.eval()
        return self._modelo

    def predict(self, textos):
        modelo = self._cargar()
        etiquetas = [modelo.config.id2label[i] for i in range(modelo.config.num_labels)]
        salidas = []
        with self._torch.no_grad():
            for ini in range(0, len(textos), self.batch):
                lote = textos[ini : ini + self.batch]
                x = self._tokenizer(
                    lote,
                    padding=True,
                    truncation=True,
                    max_length=self.max_len,
                    return_tensors="pt",
                )
                logits = modelo(**x).logits
                salidas.extend(etiquetas[i] for i in logits.argmax(-1).tolist())
        return salidas
