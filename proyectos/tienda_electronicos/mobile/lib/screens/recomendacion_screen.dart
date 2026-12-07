import 'package:material_ui/material_ui.dart';

import '../models/recomendacion.dart';
import '../services/api_service.dart';

class RecomendacionScreen extends StatefulWidget {
  final RecomendacionGarantia recomendacion;
  final int usoPrevisto;
  final int historialCliente;
  final bool reacondicionado;

  const RecomendacionScreen({
    super.key,
    required this.recomendacion,
    required this.usoPrevisto,
    required this.historialCliente,
    required this.reacondicionado,
  });

  @override
  State<RecomendacionScreen> createState() => _RecomendacionScreenState();
}

class _RecomendacionScreenState extends State<RecomendacionScreen> {
  String? _folioGenerado;
  bool _guardando = false;

  Future<void> _confirmar() async {
    setState(() => _guardando = true);
    try {
      final folio = await ApiService.registrarOrden(
        rec: widget.recomendacion,
        usoPrevisto: widget.usoPrevisto,
        historialCliente: widget.historialCliente,
        reacondicionado: widget.reacondicionado,
      );
      if (!mounted) return;
      setState(() => _folioGenerado = folio);
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text('Error al registrar: $e')));
    } finally {
      if (mounted) setState(() => _guardando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final r = widget.recomendacion;
    return Scaffold(
      appBar: AppBar(title: const Text('Resultado del Recomendador')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            color: r.corregido ? Colors.amber.shade50 : Colors.teal.shade50,
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('DECISIÓN FINAL ASIGNADA',
                      style: TextStyle(fontSize: 12, letterSpacing: 1)),
                  Text(r.claseRecomendada,
                      style: const TextStyle(
                          fontSize: 22, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 8),
                  Text(
                      'Confianza del modelo ML: ${(r.confianza * 100).toStringAsFixed(1)}%'),
                  Text(
                      'Modificado por reglas de negocio: ${r.corregido ? "SÍ (Corregido)" : "NO"}'),
                  if (r.corregido) ...[
                    const Divider(),
                    Text('Sugerencia original del modelo: ${r.sugerenciaModelo}',
                        style: const TextStyle(fontStyle: FontStyle.italic)),
                    ...r.motivosReglas.map((m) => Text('• $m',
                        style: const TextStyle(color: Colors.deepOrange))),
                  ],
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),
          const Text('Ranking de Alternativas (Probabilidades)',
              style: TextStyle(fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          ...r.ranking.map((item) => ListTile(
                dense: true,
                title: Text(item.clase),
                trailing:
                    Text('${(item.probabilidad * 100).toStringAsFixed(1)}%'),
              )),
          const SizedBox(height: 20),
          if (_folioGenerado == null)
            ElevatedButton.icon(
              onPressed: _guardando ? null : _confirmar,
              icon: const Icon(Icons.check_circle),
              label: _guardando
                  ? const Text('Registrando...')
                  : const Text('Confirmar Orden y Generar Folio'),
            )
          else
            Card(
              color: Colors.green.shade100,
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  children: [
                    const Text('¡ORDEN REGISTRADA EN SQLITE!',
                        style: TextStyle(fontWeight: FontWeight.bold)),
                    const SizedBox(height: 6),
                    SelectableText('Folio: $_folioGenerado',
                        style: const TextStyle(
                            fontSize: 24, fontWeight: FontWeight.bold)),
                  ],
                ),
              ),
            ),
        ],
      ),
    );
  }
}
