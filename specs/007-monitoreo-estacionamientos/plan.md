# Plan 007

Extender ParkingZone y su editor; añadir ParkingPlayback y ParkingExpiry independientes del módulo de entradas. Construir cronología desde DetectionFrame sin ejecutar inferencia en web. Estados y alertas persistidos transaccionalmente con versión. API autenticada por fuente, CSRF en mutaciones. Integración de avisos existente. Monitoreo muestra una fuente seleccionada y enlaces de gestión separados.

Migración aditiva; respaldo PostgreSQL custom privado antes de aplicar. Recuperación: restaurar respaldo en otra base, no reinicializar operativa. Polígonos trazados de fotogramas reales guardados en PostgreSQL; material visual privado en runtime excluido de Git. Nuevos tests PostgreSQL y navegador con material sintético, sin datos de prueba en base operativa.


T-007-05: actualizaciones parciales de parking.js con dibujo cacheado y acciones serializadas; análisis YOLO como diagnóstico explícito; retirar enlaces de gestión duplicados. Instrumentar prueba Edge para contar navegaciones documentales, redimensionamientos, cambios de controles, conservación de foco/nodos y colores stroke. Sin migración ni cambios operativos.

T-007-06: separar reproducción libre de avance persistido en parking.js; acceso principal a iniciar/continuar monitoreo, selector manual y escala dentro de details. Verificar reproducción sin sesión y tras búsqueda, pausa del reloj, errores de play, estabilidad, teclado y seis tamaños/temas con PostgreSQL aislado y Edge. Reutilizar runlocal y preparar estáticos antes de reiniciar la web autorizada para visualización.

T-007-07: ZoneForm añade cantidad/unidad, convierte en servidor al campo existente y presenta valores anteriores en la unidad adecuada; pruebas de conversión, edición, límites y permisos. No habilita edición de zonas a guardias: se conservan permisos actuales.

Ampliación autorizada de T-007-07: formulario VisitorLimitForm y ruta zone_visitor_limit con acceso de guardia limitado al plazo, serialización con Installation/zone y auditoría. Mantener zone_edit como administrador. Cambiar únicamente duración no requiere alterar parámetros de detección ni ejecutar inferencia web. Verificar aislamiento de campos, CSRF, fuentes/zonas deshabilitadas, equivalencia 90 minutos/1.5 horas y revisiones estables.
