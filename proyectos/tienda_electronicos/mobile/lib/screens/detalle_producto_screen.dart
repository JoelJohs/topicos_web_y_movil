import 'package:material_ui/material_ui.dart';

import '../models/producto.dart';
import '../services/api_service.dart';
import 'recomendacion_screen.dart';

class DetalleProductoScreen extends StatefulWidget {
  final Producto producto;
  const DetalleProductoScreen({super.key, required this.producto});

  @override
  State<DetalleProductoScreen> createState() => _DetalleProductoScreenState();
}

class _DetalleProductoScreenState extends State<DetalleProductoScreen> {
  int _usoPrevisto = 0;
  final _historialCtrl = TextEditingController(text: '2');
  late bool _reacondicionado;
  bool _enviando = false;

  @override
  void initState() {
    super.initState();
    _reacondicionado = widget.producto.esReacondicionado;
  }

  @override
  void dispose() {
    _historialCtrl.dispose();
    super.dispose();
  }

  Future<void> _evaluar() async {
    setState(() => _enviando = true);
    try {
      final historial = int.tryParse(_historialCtrl.text) ?? 0;
      final rec = await ApiService.solicitarRecomendacion(
        productoId: widget.producto.id,
        usoPrevisto: _usoPrevisto,
        historialCliente: historial,
        reacondicionado: _reacondicionado,
      );
      if (!mounted) return;
      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => RecomendacionScreen(
            recomendacion: rec,
            usoPrevisto: _usoPrevisto,
            historialCliente: historial,
            reacondicionado: _reacondicionado,
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text('Error: $e')));
    } finally {
      if (mounted) setState(() => _enviando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = widget.producto;
    return Scaffold(
      appBar: AppBar(title: Text(p.sku)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(p.nombre, style: Theme.of(context).textTheme.headlineSmall),
          const SizedBox(height: 6),
          Text('${p.marca} • \$${p.precio.toStringAsFixed(2)} MXN',
              style: const TextStyle(fontSize: 18, color: Colors.teal)),
          const SizedBox(height: 8),
          Text(p.descripcion),
          const Divider(height: 32),
          const Text('Parámetros para el Recomendador de Garantía',
              style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
          const SizedBox(height: 12),
          DropdownButtonFormField<int>(
            initialValue: _usoPrevisto,
            decoration: const InputDecoration(
              labelText: 'Entorno de uso previsto',
              border: OutlineInputBorder(),
            ),
            items: const [
              DropdownMenuItem(value: 0, child: Text('Oficina / Hogar fijo')),
              DropdownMenuItem(value: 1, child: Text('Calle / Alta movilidad')),
              DropdownMenuItem(value: 2, child: Text('Uso familiar / Niños')),
            ],
            onChanged: (v) => setState(() => _usoPrevisto = v!),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _historialCtrl,
            keyboardType: TextInputType.number,
            decoration: const InputDecoration(
              labelText: 'Compras previas del cliente',
              border: OutlineInputBorder(),
            ),
          ),
          SwitchListTile(
            title: const Text('Equipo reacondicionado (Refurbished)'),
            value: _reacondicionado,
            onChanged: (v) => setState(() => _reacondicionado = v),
          ),
          const SizedBox(height: 16),
          ElevatedButton.icon(
            onPressed: _enviando ? null : _evaluar,
            icon: const Icon(Icons.security),
            label: _enviando
                ? const Text('Evaluando modelo...')
                : const Text('Calcular Nivel de Garantía'),
          ),
        ],
      ),
    );
  }
}
