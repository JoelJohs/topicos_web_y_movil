class RespuestaAsistente {
  final String intencion;
  final String respuesta;
  final String? folio;
  final bool irARecomendador;

  RespuestaAsistente({
    required this.intencion,
    required this.respuesta,
    this.folio,
    required this.irARecomendador,
  });

  factory RespuestaAsistente.fromJson(Map<String, dynamic> json) {
    return RespuestaAsistente(
      intencion: json['intencion'] ?? 'no_se',
      respuesta: json['respuesta'] ?? '',
      folio: json['folio'],
      irARecomendador: json['ir_a_recomendador'] ?? false,
    );
  }
}
