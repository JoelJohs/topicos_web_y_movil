import 'package:material_ui/material_ui.dart';

import '../services/api_service.dart';

class _MensajeChat {
  final bool esUsuario;
  final String texto;
  final String? intencion;
  final bool irARecomendador;

  _MensajeChat({
    required this.esUsuario,
    required this.texto,
    this.intencion,
    this.irARecomendador = false,
  });
}

class ChatAsistenteScreen extends StatefulWidget {
  const ChatAsistenteScreen({super.key});

  @override
  State<ChatAsistenteScreen> createState() => _ChatAsistenteScreenState();
}

class _ChatAsistenteScreenState extends State<ChatAsistenteScreen> {
  final _msgCtrl = TextEditingController();
  final _scrollCtrl = ScrollController();
  // shortcut: historial solo en memoria de esta pantalla; persistir en BD si luego piden sesiones.
  final List<_MensajeChat> _mensajes = [
    _MensajeChat(
      esUsuario: false,
      texto:
          '¡Hola! Pregúntame por tu folio, productos del catálogo o qué cubre cada garantía.',
      intencion: 'saludo',
    ),
  ];
  bool _enviando = false;

  @override
  void dispose() {
    _msgCtrl.dispose();
    _scrollCtrl.dispose();
    super.dispose();
  }

  void _bajarAlFinal() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollCtrl.hasClients) {
        _scrollCtrl.animateTo(
          _scrollCtrl.position.maxScrollExtent,
          duration: const Duration(milliseconds: 200),
          curve: Curves.easeOut,
        );
      }
    });
  }

  Future<void> _enviar() async {
    final texto = _msgCtrl.text.trim();
    if (texto.isEmpty || _enviando) return;

    _msgCtrl.clear();
    setState(() {
      _mensajes.add(_MensajeChat(esUsuario: true, texto: texto));
      _enviando = true;
    });
    _bajarAlFinal();

    try {
      final res = await ApiService.consultarAsistente(texto);
      if (!mounted) return;
      setState(() {
        _mensajes.add(_MensajeChat(
          esUsuario: false,
          texto: res.respuesta,
          intencion: res.intencion,
          irARecomendador: res.irARecomendador,
        ));
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _mensajes.add(_MensajeChat(
          esUsuario: false,
          texto: 'Error de conexión con el asistente: $e',
          intencion: 'error',
        ));
      });
    } finally {
      if (mounted) {
        setState(() => _enviando = false);
        _bajarAlFinal();
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Asistente de Compras')),
      body: Column(
        children: [
          Expanded(
            child: ListView.builder(
              controller: _scrollCtrl,
              padding: const EdgeInsets.all(12),
              itemCount: _mensajes.length,
              itemBuilder: (_, i) {
                final m = _mensajes[i];
                return Align(
                  alignment: m.esUsuario
                      ? Alignment.centerRight
                      : Alignment.centerLeft,
                  child: Container(
                    margin: const EdgeInsets.symmetric(vertical: 4),
                    padding: const EdgeInsets.all(12),
                    constraints: const BoxConstraints(maxWidth: 320),
                    decoration: BoxDecoration(
                      color: m.esUsuario
                          ? Colors.teal.shade100
                          : Colors.grey.shade200,
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        if (!m.esUsuario && m.intencion != null)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 4),
                            child: Text(
                              'intención: ${m.intencion}',
                              style: TextStyle(
                                fontSize: 11,
                                color: Colors.teal.shade900,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ),
                        SelectableText(m.texto),
                        if (m.irARecomendador)
                          Padding(
                            padding: const EdgeInsets.only(top: 8),
                            child: OutlinedButton.icon(
                              onPressed: () => Navigator.pop(context),
                              icon: const Icon(Icons.security, size: 16),
                              label: const Text('Ir al catálogo y recomendador'),
                            ),
                          ),
                      ],
                    ),
                  ),
                );
              },
            ),
          ),
          if (_enviando) const LinearProgressIndicator(),
          SafeArea(
            child: Padding(
              padding: const EdgeInsets.all(8),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _msgCtrl,
                      decoration: const InputDecoration(
                        hintText: 'Escribe tu pregunta o folio...',
                        border: OutlineInputBorder(),
                      ),
                      onSubmitted: (_) => _enviar(),
                    ),
                  ),
                  const SizedBox(width: 8),
                  IconButton.filled(
                    onPressed: _enviando ? null : _enviar,
                    icon: const Icon(Icons.send),
                    tooltip: 'Enviar',
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
