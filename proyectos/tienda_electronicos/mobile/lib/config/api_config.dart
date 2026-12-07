/// Configuración de la URL base de la API Django.
library;

// El default depende de la plataforma donde corra la app:
// - --dart-define=API_URL=...: fija la URL al compilar el APK para una IP de red local.
// - Web: toma el mismo host desde el que se abrió la página (funciona tanto en
//   127.0.0.1 como desde el navegador de otra PC en la misma red).
// - Emulador Android: 10.0.2.2 es el alias del host desde dentro del emulador.
// - Dispositivo físico: se cambia desde la pantalla de Configuración.
import 'package:flutter/foundation.dart' show kIsWeb;

class ApiConfig {
  static const _envUrl = String.fromEnvironment('API_URL');

  static String baseUrl = _initialUrl();

  static String _initialUrl() {
    if (_envUrl.isNotEmpty) return _envUrl.replaceAll(RegExp(r'/+$'), '');
    if (kIsWeb) {
      final host = Uri.base.host.isEmpty ? '127.0.0.1' : Uri.base.host;
      final scheme =
          Uri.base.scheme.startsWith('http') ? Uri.base.scheme : 'http';
      return '$scheme://$host:8000/api';
    }
    return 'http://10.0.2.2:8000/api';
  }
}
