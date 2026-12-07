import 'package:material_ui/material_ui.dart';

import '../config/api_config.dart';

class ConfigScreen extends StatefulWidget {
  const ConfigScreen({super.key});

  @override
  State<ConfigScreen> createState() => _ConfigScreenState();
}

class _ConfigScreenState extends State<ConfigScreen> {
  late final TextEditingController _urlCtrl;

  @override
  void initState() {
    super.initState();
    _urlCtrl = TextEditingController(text: ApiConfig.baseUrl);
  }

  @override
  void dispose() {
    _urlCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Configuración de Servidor')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            TextField(
              controller: _urlCtrl,
              decoration: const InputDecoration(
                labelText: 'URL Base de la API Django',
                helperText:
                    'Emulador: http://10.0.2.2:8000/api | Web: http://127.0.0.1:8000/api',
                border: OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: 16),
            ElevatedButton(
              onPressed: () {
                final limpia = _urlCtrl.text.trim().replaceAll(RegExp(r'/+$'), '');
                final uri = Uri.tryParse(limpia);
                if (uri == null ||
                    !(uri.scheme == 'http' || uri.scheme == 'https') ||
                    uri.host.isEmpty) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(
                      content: Text(
                          'URL inválida. Ejemplo: http://192.168.1.10:8000/api'),
                    ),
                  );
                  return;
                }
                ApiConfig.baseUrl = limpia;
                Navigator.pop(context);
              },
              child: const Text('Guardar URL'),
            ),
          ],
        ),
      ),
    );
  }
}
