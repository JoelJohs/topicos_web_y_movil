"""Reglas comerciales de cobertura de garantía (patrón Policy / Strategy).

Corrigen la sugerencia base del modelo (mini-LLM o RandomForest) cuando aplica
alguna política obligatoria de la tienda.
"""


def aplicar_reglas(
    prediccion_base: str,
    *,
    precio: float,
    uso: int,
    historial: int,
    reacondicionado: int,
) -> tuple[str, list[str]]:
    decision_final = prediccion_base
    motivos: list[str] = []

    # Regla 1: Restricción comercial en reacondicionados
    if reacondicionado == 1 and decision_final == "EXTENDIDA":
        decision_final = "GARANTIA_BASICA"
        motivos.append(
            "Regla Reacondicionado: Artículos refurbished no aplican para "
            "Garantía Extendida; se ajusta a Básica."
        )

    # Regla 2: Riesgo crítico por alto valor en calle/movilidad
    if precio >= 22000 and uso == 1 and decision_final != "TOTAL_DANOS_ROBO":
        decision_final = "TOTAL_DANOS_ROBO"
        motivos.append(
            "Regla Riesgo Alto: Equipo >= $22,000 en movilidad exige cobertura "
            "Total contra Daños y Robo."
        )

    # Regla 3: Beneficio de lealtad para clientes recurrentes
    if (
        historial >= 10
        and decision_final == "GARANTIA_BASICA"
        and reacondicionado == 0
    ):
        decision_final = "EXTENDIDA"
        motivos.append(
            "Regla Lealtad: Cliente frecuente (>=10 compras) recibe upgrade "
            "gratuito a Garantía Extendida."
        )

    return decision_final, motivos
