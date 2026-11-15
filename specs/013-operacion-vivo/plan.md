# Plan 013

1. Congelar inventario del árbol con cambios previos y dependencias de rutas, modelos, archivos privados y pruebas. La inspección inicial localizó LiveCamera, LiveStay y LiveExpiry, mientras turnos y transporte SMS requieren desarrollo.
2. Resolver destinatarios y número de fuentes para fijar cambios de datos. Preparar migraciones aditivas de visitas vivas, contacto, turnos y entrega SMS. Mantener evidencia y duración de estancias vivas anteriores.
3. Implementar primero recorrido operativo con plantillas Django y CSS/JS actuales. Registro contextual y revisión de alerta con motivo. Exportación privada de operación viva.
4. Implementar turnos y outbox SMS con adaptador de proveedor y modo de prueba. Activación real requiere configuración y autorización de envío.
5. Respaldar datos y medios privados, comprobar recuperación en base separada y presentar inventario exacto de borrado. Ejecutar únicamente la eliminación MP4 autorizada tras aprobar el incremento.
6. Retirar rutas, plantillas, scripts y dependencias exclusivamente MP4 cuando el nuevo recorrido y su actualización estén probados. Conservar cadena de migraciones. Ajustar pruebas según las sustituciones documentadas.
7. Verificar PostgreSQL, navegador, permisos, fallos y recuperación. Registrar resultados actuales, límites físicos y uso.

Reversión de código mediante diff propio conservando cambios previos. La recuperación de datos borrados exige restaurar el respaldo en una base separada y acordar la recuperación operativa. Bajar migraciones eliminando nuevas tablas perdería registros nuevos. No usar esa vía automáticamente.
