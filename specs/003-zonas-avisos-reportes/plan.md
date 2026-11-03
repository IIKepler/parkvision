# Plan 003

## Plan RF-003-09: eliminación confirmada

Alcance solicitado y confirmado por el usuario el 13 de octubre de 2026. Reutilizar patrón de `camera_delete`, sin eliminar fuentes ni archivos. Añadir ruta `zone_delete`, vista en `zone_views.py`, enlace con icono local en `zones.html` y plantilla de confirmación. Bloquear administrador, fuente, zona y evaluaciones antes de borrar sus alertas/evaluaciones y finalmente la zona. Los bloqueos existentes de fuente al encolar y de evaluación al persistir resultados evitan carreras con el worker. Mantener PROTECT y todos los contratos actuales.

Añadir evento de auditoría `zone_deleted`; su migración solo actualiza choices en el estado de Django, sin columnas nuevas ni transformación de datos. Reversión de ese metadato no recupera zonas borradas: conservar auditoría, y para datos utilizar copia anterior en una base aislada antes de acordar cualquier restauración operativa. No ejecutar borrados reales para comprobar el botón.

Pruebas: baseline y regresiones PostgreSQL, confirmación obligatoria, permisos/CSRF, aislamiento entre zonas de una misma cámara, todas las revisiones, rollback, evaluación en curso, PDF/feed posterior. Suite UI con cancelación, teclado, claro/oscuro, móvil/escritorio y eliminación de fixture sintética; actualizar trazabilidad/resultados al terminar.

[Spec](spec.md). Mapa retrospectivo de integración; nuevas funciones y migraciones NO autorizadas por esta documentación.

| Requisitos | Archivos existentes | Responsabilidad |
|---|---|---|
| RF-003-01 | [zone_forms.py](../../operations/zone_forms.py), [zone_views.py](../../operations/zone_views.py), [zones.js](../../static/js/zones.js) | Geometría, permisos y revisión de zona |
| RF-003-02, RF-003-03 | [zones_engine.py](../../operations/zones_engine.py), [models.py](../../operations/models.py) | Intervalos, reglas, snapshots y razones de alerta |
| RF-003-04 | [notifications.py](../../operations/notifications.py) | Observación autenticada, deduplicación y recuperación técnica |
| RF-003-05 | [notifications.js](../../static/js/notifications.js), [partial](../../templates/partials/notifications.html), [base](../../templates/base.html), [accessibility.css](../../static/css/accessibility.css) | Popover, contador, foco, cierre y sonido |
| RF-003-06, RNF-003-01 | [zone_views.py](../../operations/zone_views.py), [notifications.py](../../operations/notifications.py), [video.py](../../operations/video.py) | Revisión transaccional y visibilidad; conservación salvo eliminación confirmada RF-002-06 |
| RF-003-07 | [reports.py](../../operations/reports.py), [zone_views.py](../../operations/zone_views.py) | PDF generado localmente y descarga privada |

## Datos, contratos y recuperación

No modificar rutas ni respuesta del feed, clases canónicas, cajas, notas ni permisos. Migraciones históricas 0007/0008: conservar; no reejecutar ni revertir por adoptar SDD. Nueva migración: ninguna. Recuperación de un futuro cambio de datos exige respaldo y restauración en otra base conforme a [AVISOS](../../docs/AVISOS.md) y [RECUPERACION](../../docs/RECUPERACION.md).

## Pruebas previstas ante cambios futuros

Repetir tests de zonas/notificaciones y flujo UI en base separada. Revisar límite exacto y justo después de 5/30 s, huecos, restricciones inactivas, roles, CSRF, deduplicación, foco/sonido, revisión concurrente cuando corresponda y PDF largo. El [registro](validation.md) distingue tests existentes de cobertura aún pendiente.

Riesgos a no ocultar: tiempo de video frente a tiempo real, sonido bloqueado por navegador, sucesión de objetos, pérdida de observación y autorización no disponible. No se propone resolverlos afirmando que la detección identifica a una persona o vehículo.

## Plan propuesto para RF-003-08

13 de octubre: aprobado por el usuario con «Dale»; implementar y probar en base aislada. No aplicar la migración operativa sin respaldo/autorización. Geometría con Shapely 2.1.2 local (BSD-3-Clause; GEOS incluido en wheels, LGPL); NumPy 2.5.2 ya presente para visión, requerido también en instalación web. Sin carga de YOLO en web.

1. Validar representación y pruebas base de zonas. Preparar migración aditiva para vértices opcionales en ParkingZone y en el snapshot ZoneEvaluation. Ausencia de vértices conserva exactamente el rectángulo y el formato bounds existente. No transformar o reinterpretar filas históricas.
2. Actualizar validación de modelo/formulario (`models.py`, `zone_forms.py`) y guardado/revisión (`zone_views.py`). Mantener URLs, roles y CSRF. Los campos rectangulares siguen siendo compatibles; para polígonos su envolvente no decide pertenencia.
3. Añadir selector de forma, trazado por puntos, cierre y ajuste en `zone_form.html`/`zones.js`, con controles grandes, teclado/coordenadas y estado de dibujo pendiente. Cambios de fuente o reinicio no deben guardar silenciosamente una geometría previa sobre otra imagen.
4. Adaptar `zones_engine.py` a pertenencia por forma y copiar vértices al crear la evaluación. Elegir una primitiva geométrica probada tras revisar dependencias, sin importar YOLO al servidor web ni instalar paquetes sin justificar necesidad/licencia. Conservar cortes por muestras ausentes, umbrales y deduplicación.
5. Renderizar la forma histórica en `alert_detail.html`/`zones.js` y adaptar las descripciones de `reports.py`. No ampliar los tipos de alerta.
6. Añadir pruebas backend de compatibilidad, geometría, snapshots, pertenencia, permisos y PDF; ampliar `test_zones.py`, pruebas de avisos y `check_video_ui.py`. Verificar antes/después con PostgreSQL separado y MP4 sintético; inspeccionar capturas escritorio/móvil claro/oscuro.

Recuperación: respaldar antes de aplicar cualquier migración operativa, explicar alcance y obtener autorización de aplicación. Probar migración sobre base aislada. La migración aditiva no borra rectángulos; revertir eliminando campos perdería polígonos y NO será una recuperación automática. Si ya existen polígonos, no ejecutar el motor antiguo que solo entiende envolventes: conservar la base intacta y restaurar el respaldo en otra base para verificar recuperación y acordar cualquier cambio de servicio. Mantener historial nuevo y copia actual antes de una eventual restauración; no reinicializar datos.

T-003-13: extraer borrado individual a helper compartido, agregar endpoint POST de selección/confirmación, bloquear fuentes ordenadas y zonas dentro de una transacción con administrador revalidado. Firmar IDs/nombre/revisión/fuente y verificar al confirmar para evitar cambios silenciosos. Casillas externas asociadas a formulario dedicado para evitar formularios anidados; JS local con contador, seleccionar página y limpiar, compatible con teclado. Probar atomicidad, permisos/CSRF, selección alterada y conservación de otras zonas/sesiones; QA Edge aislada y responsive. Sin migración.
