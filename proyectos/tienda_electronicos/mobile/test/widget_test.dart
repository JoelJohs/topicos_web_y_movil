// Smoke test del cliente de la tienda de electrónicos.
//
// Verifica que la app arranca y que la pantalla de catálogo pinta su
// estructura (AppBar + buscador). No llama a la red: el estado inicial
// muestra el indicador de carga.

import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'package:tienda_electronicos/main.dart';

void main() {
  testWidgets('la app arranca y muestra el catálogo',
      (WidgetTester tester) async {
    await tester.pumpWidget(const TiendaElectronicosApp());

    expect(find.text('Electrónicos & Garantías'), findsOneWidget);
    expect(find.byType(TextField), findsOneWidget);
    expect(find.byType(CircularProgressIndicator), findsOneWidget);
  });
}
