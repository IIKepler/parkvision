# Plan 012 · propuesta de integración

## Ejecución vigente · 09-11-2026

Plan aprobado con «Si» junto con 011. Implementación en el checkout existente; sin reconstrucción ni dependencias nuevas. Archivo de vista nuevo `monitor_grid.html` con `monitor_tile.html`; el template histórico permanece. Visitas usa `visit_center.html`, dashboard `dashboard_metrics.html`; agregación `monitor_metrics.py`. Cámara reutiliza los módulos concretos documentados en plan 011. [Evidencia y pendientes](validation.md). Migraciones 0013/0014 aplicadas tras recuperación comprobada. Las observaciones de la fase inicial que siguen se conservan como historia.

Fecha: 09-11-2026. Código base inspeccionado: main, `21582c1856b061093cdb851de57e1780fd1e1be4`. Árbol limpio antes de esta documentación. Implementación pendiente de aprobación única de [spec 012](spec.md) y alcance de [011](../011-camara-en-vivo/spec.md).

## Hallazgos actuales

- `operations/views.py:monitoring` entrega una sola fuente en `page_obj`; encoger CSS no produce cuatro cámaras. `monitor_context` introduce Visitas en esa misma pantalla.
- `templates/operations/monitoring.html` contiene selector, pestañas, formulario/sesión lateral y hub de visitas; `parking-mode`/`parking-scale` son IDs fijos que deben volverse únicos al repetir fichas.
- `static/js/parking.js` ya itera por raíz, pero exige controles que hoy siempre existen. `app.js` y `analysis.js` también esperan loop/retry/fullscreen. No retirar HTML sin adaptar contratos del DOM y pruebas.
- `parking_views.control(create)` siempre inserta un registro, aunque ya exista una sesión; el bloqueo por fuente serializa pero no hace idempotente la creación. Los demás comandos usan id/version y devuelven 409 ante cambios.
- `operations/visit_views.py:monitor_url/session_destination` y los formularios apuntan al contexto Monitoreo. `/visitas/` actualmente es historial; hay que recuperar un acceso funcional completo, no solo añadir un enlace lateral.
- `parking.js` actualmente dibuja relleno y texto además del contorno; parte de la documentación antigua habla de «solo trazo». No atribuir esta diferencia al mosaico ni revertir el HUD actual. Se conserva su comportamiento, sujeto a lectura en fichas compactas.
- No existen `live_capture`, `live_monitor`, modelos Live ni comando de vivo. Se reutiliza la propuesta 011, no se presenta como conexión ya implementada.
- `dashboard.html` muestra conteos de videos, zonas, evaluaciones y presencia pendiente; no calcula libres/ocupados. `views.dashboard` ya separa usuarios/auditoría del administrador, útil para conservar el control por rol.
- `ParkingPlayback.states/zones/version` permite métricas sobre muestras guardadas; no hay campo de reproducción vigente ni identidad de plaza física común entre cámaras. No inventar «conectadas», capacidad física ni simultaneidad por sumar sesiones.
- `notification_feed` es POST porque observe_processing/observe_visits pueden escribir; el dashboard no debe llamarlos desde GET. Reutilizar filtros de visibilidad para contar registros persistidos de todos los tipos sin limitarse a la lista de 20 elementos del feed.

## Pasos y archivos previstos

| Paso | Archivos | Cambio mínimo previsto |
|---|---|---|
| Línea base | tests accounts/operations, scripts/check_parking_ui.py y check_visit_workspace_ui.py | Ejecutar regresiones antes y registrar fallos previos en PostgreSQL aislado. |
| Mosaico | operations/views.py, monitoring.html, parcial de ficha propuesto, CSS parking/identity con alcance local | Cuatro fuentes habilitadas por página y ficha compacta; conservar fuente por URL como foco/detalle compatible, sin filtrar silenciosamente el mosaico. |
| Inicio al play | parking_views.py, parking.js, app.js, analysis.js | Operación aditiva `ensure` en el POST existente; bloqueo por fuente, análisis/zona compatibles, no duplicación, errores explícitos. Mantener create/tick/occupancy y respuestas existentes. Adaptar play nativo y botón propio; no ejecutar inferencia. |
| Detalle y vida de ficha | monitoring.html/parciales, parking.js, CSS local | Detalle/expansión sin clonar reproductor activo; campos con IDs por fuente, limpieza de timers, pausa/guardado al paginar y accesibilidad. |
| Visitas aparte | visit_views.py, visits.html, visit_hub/workspace y base.html, visits.js | Recorrido completo desde Visitas: elegir contexto de fuente, registrar/revisar/salir; conservar URLs y convertir enlaces contextuales anteriores mediante redirección segura. |
| Métricas compartidas | operations/monitor_metrics.py propuesto, views.dashboard, rutas aditivas privadas, tests/test_monitor_metrics.py propuesto | Agregación de lectura de snapshots compatibles, denominadores, unknown, origen/tiempo; respuesta filtrada en servidor y consultas acotadas sin N+1 por cada zona. |
| Panel operativo | monitoring.html, dashboard.html/parciales, parking.js, CSS local | Franja compacta por origen, coherencia con overlay y resumen de espacios; tarjetas operativas del guardia. Reducir decoración/espaciado antes que texto para conservar 2×2. |
| Panel administrativo | views.dashboard, dashboard.html/parciales, JS/CSS locales propuestos | Comparación por cámara, cobertura, cola, usuarios y actividad real; gráfico SVG/CSS local con alternativa textual. Panel en Inicio, sin desplazar cámaras de Monitoreo. |
| Cámara real | Modelos/rutas/controladores/comando descritos en plan 011 | Captura y detector separados del web, reloj real, imagen privada reciente, plazas/huecos/permanencias/avisos; integración como apartado propio de Monitoreo. |
| Verificación | tests/test_parking.py, test_visit_workspace.py, test_video.py, tests/test_live* propuestos; runners existentes y check_monitor_grid_ui.py/check_live_ui.py propuestos | Comprobar aislamiento de cuatro fuentes, permisos, errores, relojes y no regresión de visitas/alertas/PDF; distinguir fixture de Android real. |

## Contrato al reproducir

1. GET muestra estado y metadatos sin crear sesiones. La primera acción humana de play provoca ensure de detección cuando la ficha es apta.
2. El servidor, bajo el bloqueo por fuente, comprueba actor, visibilidad, zonas actuales y análisis completo. Reutiliza la sesión automática compatible existente; crea una sola cuando no existe ninguna. Si la última sesión es manual, acabada o incompatible, devuelve un motivo explícito sin convertirla/reiniciarla. La creación explícita previa se conserva en detalle.
3. El cliente posiciona en el cursor guardado antes de avanzar; solo envía ticks tras reproducción efectiva. Rechazo de autoplay, archivo roto o fallo de red deja el reloj sin avanzar y explica el problema. Sin análisis/plazas puede reproducir como revisión, con desconocido visible.
4. Pausar, inspeccionar, fin y cambio de página no crean otra sesión. Buscar marca revisión y no suma saltos. Reproducir vuelve al cursor persistido salvo que el usuario haya elegido expresamente revisar sin tiempos. SimulationSession de visitas no participa.
5. Control por versión conserva conflictos entre pestañas. Un POST de ensure repetido no debe vencer el control posterior por versión ni permitir dos controladores sumando el mismo intervalo.

## Vivo y coordinación con 011

Se mantiene el diseño completo de 011, con una cámara fija MJPEG HTTP privada, validación estricta del destino y secretos configurados localmente. Cargar la página no abre el stream. La captura y la inferencia ocurren en procesos separados del web; no exponer URL/credenciales al guardia. Probar solo destinos autorizados, sin escanear redes ni modificar firewall.

Separar compatibilidad del lector con un stream sintético, implementación y pruebas deterministas, y prueba Android final. La prueba física deja de bloquear las tareas independientes; sigue siendo obligatoria para declarar conexión real. No cambiar los umbrales propuestos de 011 ni prometer que la maqueta sea reconocida.

La reproducción MP4 usa detecciones persistidas y puede coexistir con vivo. Para nuevas inferencias, respetar exclusión del recurso GPU, prioridad de vivo y espera visible de la cola, sin abortar trabajos MP4 en curso ni confundirlo con falla de conexión. Detener/fallar vivo no debe dejar retenido el recurso ni activar una cámara detenida al reiniciar.

## Migración, entrega y reversión

Las métricas son derivadas de datos existentes y de los nuevos modelos de vivo de 011; no necesitan persistencia nueva ni migración propia. El endpoint común de lectura filtra por rol antes de serializar; cualquier endpoint exclusivamente administrativo verifica administrador en servidor. La reversión del dashboard conserva las rutas anteriores, los registros y las reglas de visibilidad.

Sin migración prevista para 012; la de 011 añade tablas/campos sin transformar orígenes previos. Confirmar número libre, realizar ensayo desde esquema anterior y restaurar respaldo privado en base separada antes de aplicar en operativa. Comparar contenido previo, no solo conteos; registrar tablas aditivas esperadas y prueba de recuperación. No volcar datos sensibles a documentación.

Entregar código y documentación probados antes de habilitar operativa. Reiniciar únicamente procesos locales del proyecto identificados si hace falta para cargar el cambio autorizado; nunca por leer esta propuesta. Reversión preserva tablas nuevas: detener vivo, volver al código previo del incremento y verificar MP4/visitas; ninguna eliminación de datos ni git reset destructivo.

## Riesgos y comprobaciones

- Cuatro decodificadores elevan CPU/memoria; medir localmente, limitar a fuentes visibles y carga metadata. No inferir capacidad por conseguir cuatro tarjetas.
- A 1366×768 usar alto acotado de imagen sin recorte, herramientas fuera del mosaico y tipografía legible. Prueba adicional con zoom 200 % prioriza acceso y desplazamiento, no cuatro cámaras simultáneas.
- Evitar scripts que dependan de controles eliminados, IDs repetidos, canvas asociados a otra cámara, errores silenciosos y temporizadores huérfanos.
- Probar permisos admin/guard/anónimo/inactivo, CSRF, 409, doble click/dos pestañas, reproducción fallida, fin/búsqueda/pausa, zonas revisadas, análisis borrado, desconexión y datos anteriores.
- Métricas: validar partición T=L+O+D, denominador sin desconocidos, cero zonas/cero observaciones, filtro is_parking, fuentes deshabilitadas, múltiples sesiones, nombres de plaza repetidos, manual separado, MP4 pausado/inspección, vivo caducado, cuenta de alertas mayor de 20, GET sin escrituras y ausencia de datos administrativos en respuestas guardia. Los gráficos no representan sincronía temporal entre MP4.
- Usar MP4/stream sintéticos identificados en base QA. Android: conectar, observar imagen cambiante, cortar/reconectar y medir frescura real; no declarar precisión, seguridad auditada o aceptación con tests sintéticos.

No se añaden frameworks ni paquetes por este plan. Dependencias instaladas actuales bastan para diseñar; cualquier necesidad real nueva se justificará antes de instalar. Skills disponibles: computer-use para inspección interactiva si se necesita; se leyeron sus instrucciones de entrada, sin ejecutar UI en esta fase. No hay skill específica Django, diseño frontend o seguridad identificada en el catálogo de esta sesión. Las suites Playwright existentes son herramientas del proyecto, no una skill inventada.
