import 'package:material_ui/material_ui.dart';

import '../models/producto.dart';
import '../services/api_service.dart';
import 'chat_asistente_screen.dart';
import 'config_screen.dart';
import 'detalle_producto_screen.dart';

class CatalogoScreen extends StatefulWidget {
  const CatalogoScreen({super.key});

  @override
  State<CatalogoScreen> createState() => _CatalogoScreenState();
}

class _CatalogoScreenState extends State<CatalogoScreen> {
  final _searchCtrl = TextEditingController();
  final _folioCtrl = TextEditingController();
  List<Producto> _productos = [];
  bool _cargando = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _cargar();
  }

  @override
  void dispose() {
    _searchCtrl.dispose();
    _folioCtrl.dispose();
    super.dispose();
  }

  Future<void> _cargar([String q = '']) async {
    setState(() {
      _cargando = true;
      _error = null;
    });
    try {
      final lista = await ApiService.listarProductos(query: q);
      if (!mounted) return;
      setState(() => _productos = lista);
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = 'Error de conexión: $e');
    } finally {
      if (mounted) setState(() => _cargando = false);
    }
  }

  Future<void> _buscarFolioDialog() async {
    showDialog(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Consultar Orden por Folio'),
        content: TextField(
          controller: _folioCtrl,
          decoration: const InputDecoration(hintText: 'Ej. A1B2C3D4'),
        ),
        actions: [
          TextButton(
            onPressed: () async {
              final folio = _folioCtrl.text.trim();
              if (folio.isEmpty) return;
              Navigator.pop(context);
              try {
                final orden = await ApiService.consultarFolio(folio);
                if (!mounted) return;
                showDialog(
                  context: context,
                  builder: (_) => AlertDialog(
                    title: Text('Folio ${orden['folio']}'),
                    content: Text(
                      'Producto: ${orden['producto_detalle']['nombre']}\n'
                      'Garantía asignada: ${orden['garantia_asignada']}\n'
                      'Confianza IA: ${(orden['confianza'] * 100).toStringAsFixed(1)}%\n'
                      'Corregido por reglas: ${orden['fue_corregido'] ? "Sí" : "No"}',
                    ),
                  ),
                );
              } catch (e) {
                if (!mounted) return;
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(content: Text('No se encontró el folio: $e')),
                );
              }
            },
            child: const Text('Buscar'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Electrónicos & Garantías'),
        actions: [
          IconButton(
            icon: const Icon(Icons.chat_bubble_outline),
            tooltip: 'Asistente de Compras',
            onPressed: () => Navigator.push(
              context,
              MaterialPageRoute(builder: (_) => const ChatAsistenteScreen()),
            ),
          ),
          IconButton(
            icon: const Icon(Icons.receipt_long),
            tooltip: 'Consultar Folio',
            onPressed: _buscarFolioDialog,
          ),
          IconButton(
            icon: const Icon(Icons.settings),
            tooltip: 'Configurar URL',
            onPressed: () async {
              await Navigator.push(
                context,
                MaterialPageRoute(builder: (_) => const ConfigScreen()),
              );
              _cargar(_searchCtrl.text);
            },
          ),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(12),
            child: TextField(
              controller: _searchCtrl,
              decoration: InputDecoration(
                hintText: 'Buscar laptop, celular, SKU...',
                prefixIcon: const Icon(Icons.search),
                suffixIcon: IconButton(
                  icon: const Icon(Icons.clear),
                  onPressed: () {
                    _searchCtrl.clear();
                    _cargar();
                  },
                ),
                border: const OutlineInputBorder(),
              ),
              onSubmitted: _cargar,
            ),
          ),
          Expanded(
            child: _cargando
                ? const Center(child: CircularProgressIndicator())
                : _error != null
                    ? Center(
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Text(_error!, textAlign: TextAlign.center),
                            const SizedBox(height: 8),
                            ElevatedButton(
                              onPressed: () => _cargar(_searchCtrl.text),
                              child: const Text('Reintentar'),
                            ),
                          ],
                        ),
                      )
                    : _productos.isEmpty
                        ? const Center(
                            child: Text('No se encontraron productos'))
                        : ListView.builder(
                        itemCount: _productos.length,
                        itemBuilder: (_, i) {
                          final p = _productos[i];
                          return ListTile(
                            leading: Icon(p.esReacondicionado
                                ? Icons.recycling
                                : Icons.devices),
                            title: Text(p.nombre),
                            subtitle: Text(
                                '${p.marca} • ${p.categoriaNombre} ${p.esReacondicionado ? "(Reacond.)" : ""}'),
                            trailing: Text('\$${p.precio.toStringAsFixed(0)}',
                                style: const TextStyle(
                                    fontWeight: FontWeight.bold)),
                            onTap: () => Navigator.push(
                              context,
                              MaterialPageRoute(
                                builder: (_) =>
                                    DetalleProductoScreen(producto: p),
                              ),
                            ),
                          );
                        },
                      ),
          ),
        ],
      ),
    );
  }
}
