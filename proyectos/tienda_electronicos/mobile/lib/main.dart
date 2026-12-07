import 'package:flutter/semantics.dart';
import 'package:material_ui/material_ui.dart';

import 'screens/catalogo_screen.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  // Con ?a11y=1 se activa el árbol de accesibilidad (semántica) de Flutter.
  // Lo usan lectores de pantalla y la automatización de capturas
  // (capturas/tomar_capturas.py); sin el parámetro nada cambia.
  if (Uri.base.queryParameters.containsKey('a11y')) {
    SemanticsBinding.instance.ensureSemantics();
  }
  runApp(const TiendaElectronicosApp());
}

class TiendaElectronicosApp extends StatelessWidget {
  const TiendaElectronicosApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Tienda Electrónicos',
      theme: ThemeData(colorSchemeSeed: Colors.teal, useMaterial3: true),
      home: const CatalogoScreen(),
    );
  }
}
