class RankingItem {
  final String clase;
  final double probabilidad;

  RankingItem({required this.clase, required this.probabilidad});

  factory RankingItem.fromJson(Map<String, dynamic> json) {
    return RankingItem(
      clase: json['clase'],
      probabilidad: (json['probabilidad'] as num).toDouble(),
    );
  }
}

class RecomendacionGarantia {
  final int productoId;
  final String productoNombre;
  final String sugerenciaModelo;
  final String claseRecomendada;
  final double confianza;
  final bool corregido;
  final List<String> motivosReglas;
  final List<RankingItem> ranking;

  RecomendacionGarantia({
    required this.productoId,
    required this.productoNombre,
    required this.sugerenciaModelo,
    required this.claseRecomendada,
    required this.confianza,
    required this.corregido,
    required this.motivosReglas,
    required this.ranking,
  });

  factory RecomendacionGarantia.fromJson(Map<String, dynamic> json) {
    return RecomendacionGarantia(
      productoId: json['producto_id'],
      productoNombre: json['producto_nombre'] ?? '',
      sugerenciaModelo: json['sugerencia_modelo'],
      claseRecomendada: json['clase_recomendada'],
      confianza: (json['confianza'] as num).toDouble(),
      corregido: json['corregido'] ?? false,
      motivosReglas: List<String>.from(json['motivos_reglas'] ?? []),
      ranking: (json['ranking'] as List)
          .map((e) => RankingItem.fromJson(e))
          .toList(),
    );
  }
}
