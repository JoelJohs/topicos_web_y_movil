# tienda_electronicos — cliente móvil (Flutter)

App de catálogo de electrónicos con recomendador de garantía. Conecta al
backend Django en `../backend` (ver el README de la raíz del proyecto para
instalación completa).

## Comandos

```bash
flutter pub get     # dependencias
flutter analyze     # lint estático
flutter test        # smoke test
flutter run         # en emulador o dispositivo conectado
```

## Configuración

La URL de la API se cambia desde la pantalla **Configuración de
Servidor** (ícono de engranaje en el AppBar). Por defecto:
`http://10.0.2.2:8000/api` (emulador Android).

Documentación Flutter: https://docs.flutter.dev
