import 'dart:convert';

import 'package:http/http.dart' as http;

import '../config/api_config.dart';
import '../models/producto.dart';
import '../models/recomendacion.dart';
import '../models/respuesta_asistente.dart';

/// Fachada HTTP: oculta URIs, cabeceras, timeouts y decodificación UTF-8
/// a las pantallas de Flutter.
class ApiService {
  static Future<List<Producto>> listarProductos({String query = ''}) async {
    final uri = Uri.parse('${ApiConfig.baseUrl}/productos/')
        .replace(queryParameters: query.isNotEmpty ? {'q': query} : null);
    final res = await http.get(uri).timeout(const Duration(seconds: 8));
    if (res.statusCode != 200) throw Exception('Error HTTP ${res.statusCode}');
    final List data = jsonDecode(utf8.decode(res.bodyBytes));
    return data.map((e) => Producto.fromJson(e)).toList();
  }

  static Future<RecomendacionGarantia> solicitarRecomendacion({
    required int productoId,
    required int usoPrevisto,
    required int historialCliente,
    required bool reacondicionado,
  }) async {
    final res = await http
        .post(
          Uri.parse('${ApiConfig.baseUrl}/recomendar/'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({
            'producto_id': productoId,
            'uso_previsto': usoPrevisto,
            'historial_cliente': historialCliente,
            'reacondicionado': reacondicionado ? 1 : 0,
          }),
        )
        .timeout(const Duration(seconds: 8));
    if (res.statusCode != 200) {
      throw Exception('Error al recomendar: ${res.body}');
    }
    return RecomendacionGarantia.fromJson(
        jsonDecode(utf8.decode(res.bodyBytes)));
  }

  static Future<String> registrarOrden({
    required RecomendacionGarantia rec,
    required int usoPrevisto,
    required int historialCliente,
    required bool reacondicionado,
  }) async {
    final res = await http
        .post(
          Uri.parse('${ApiConfig.baseUrl}/ordenes/'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({
            'producto_id': rec.productoId,
            'uso_previsto': usoPrevisto,
            'historial_cliente': historialCliente,
            'reacondicionado': reacondicionado ? 1 : 0,
          }),
        )
        .timeout(const Duration(seconds: 8));
    if (res.statusCode != 201) throw Exception('Error al registrar orden');
    final data = jsonDecode(utf8.decode(res.bodyBytes));
    return data['folio'];
  }

  static Future<Map<String, dynamic>> consultarFolio(String folio) async {
    final res = await http
        .get(Uri.parse('${ApiConfig.baseUrl}/ordenes/$folio/'))
        .timeout(const Duration(seconds: 8));
    if (res.statusCode != 200) throw Exception('Folio no encontrado');
    return jsonDecode(utf8.decode(res.bodyBytes));
  }

  static Future<RespuestaAsistente> consultarAsistente(String mensaje) async {
    final res = await http
        .post(
          Uri.parse('${ApiConfig.baseUrl}/asistente/'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({'mensaje': mensaje}),
        )
        .timeout(const Duration(seconds: 8));
    if (res.statusCode != 200) {
      throw Exception('Error del asistente (${res.statusCode})');
    }
    return RespuestaAsistente.fromJson(jsonDecode(utf8.decode(res.bodyBytes)));
  }
}
