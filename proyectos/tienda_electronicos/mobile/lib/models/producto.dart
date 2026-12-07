class Producto {
  final int id;
  final String sku;
  final String nombre;
  final String marca;
  final String descripcion;
  final double precio;
  final int categoria;
  final String categoriaNombre;
  final bool esReacondicionado;
  final int stock;

  Producto({
    required this.id,
    required this.sku,
    required this.nombre,
    required this.marca,
    required this.descripcion,
    required this.precio,
    required this.categoria,
    required this.categoriaNombre,
    required this.esReacondicionado,
    required this.stock,
  });

  factory Producto.fromJson(Map<String, dynamic> json) {
    return Producto(
      id: json['id'],
      sku: json['sku'],
      nombre: json['nombre'],
      marca: json['marca'],
      descripcion: json['descripcion'],
      precio: double.parse(json['precio'].toString()),
      categoria: json['categoria'],
      categoriaNombre: json['categoria_nombre'] ?? '',
      esReacondicionado: json['es_reacondicionado'] ?? false,
      stock: json['stock'] ?? 0,
    );
  }
}
