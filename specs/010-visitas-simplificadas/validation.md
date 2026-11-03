# Validación 010

21-10-2026. Implementado tras autorización «dale» del usuario. Monitoreo integra Espacios/Visitas por cámara; se retira el enlace lateral independiente. Un único reproductor principal por vista, reloj de visitas separado, formularios compactos en diálogo nativo con páginas alternativas, historial/datos técnicos plegados. Móvil presenta visitas activas como fichas. Sin migraciones ni eliminación/modificación de registros operativos; fixtures y medios sintéticos en bases temporales.

## Evidencia actual

- `manage.py check`: sin incidencias.
- Primera regresión focalizada: 28/29 aprobadas; único fallo era una aserción antigua que exigía texto Configuración en el lateral. Se actualizó para verificar el acceso real de Perfil (`data-account-settings`), conforme a la retirada solicitada anteriormente.
- `manage.py test operations.tests.test_visit_workspace operations.tests.test_visits operations.tests.test_parking accounts.tests.test_account_ui --noinput`: 37 aprobadas contra PostgreSQL aislado. Incluye GET sin creación/avance, aislamiento por cámara, una vista principal sin reproductor de plazas en modo visitas, registro inválido/duplicado, historial separado, CSRF, permisos de cámara deshabilitada, versiones obsoletas del reloj, vencimiento, reconocimiento sin salida y confirmación de cierre.
- `manage.py test accounts operations --noinput`: 172 pruebas aprobadas. Los mensajes de evaluación sin muestras/video inválido proceden de casos negativos; el resultado final es OK. Suite completa ejecutada después de los cambios backend y de plantillas compactas; ajuste CSS móvil final comprobado con el runner visual.
- `scripts/check_visit_workspace_ui.py`: aprobado en Edge 155.0.4283.62, video MP4 sintético y observaciones conocidas; registro desde Monitoreo, avance, vencimiento, reconocimiento, salida y segunda visita activa. Ambos roles, claro/oscuro y 1440/768/390 px; 26 capturas, sin errores JS ni desbordamiento horizontal de página. Diálogo visible antes de capturar; Escape cierra y recupera foco. Cámara no preparada muestra indicación única. Evidencia local en `runtime/ui/visit-workspace/report.json` y capturas fuera de Git.
- Inspección visual: formulario de registro en escritorio, revisión de visita móvil oscura y espacio de visitas móvil/escritorio oscuro. Controles y texto legibles; tabla móvil convertida a fichas para evitar desplazamiento lateral de acciones.
- Ruff de archivos Python afectados y runner, collectstatic y `git diff --check`: correctos. No nuevas dependencias.

## Correcciones durante la verificación

Se evitó perder un comando al coincidir con actualización del reloj; los envíos esperan la versión vigente de un refresco en curso. Se corrigió acceso a la URL del formulario mediante getAttribute: un control llamado action podía ocultar la propiedad del formulario. Tras guardar, la lista se actualiza aunque el foco vuelva a un enlace anterior, recuperándolo en Registrar visita si el elemento desapareció. El runner se ajustó para recargar explícitamente al repetir la misma URL y esperar el diálogo antes de capturarlo.

## Límites

Servidor runserver existente recargado mediante cambio de fecha del archivo de configuración (sin modificar su contenido). Comprobación HTTP local: acceso 200, `css/visits.e71502a13094.css` 200 y `js/visits.01279b2f9294.js` 200; proceso de autorecarga renovado. No se inició otro servidor ni se cambiaron datos operativos para esta comprobación.

Las pruebas verifican flujos y presentación; no precisión de YOLO, identidad de vehículos, validación de terreno ni certificación WCAG. El reloj de visitas no se unifica con el de plazas; navegar no lo pausa, y se indica en pantalla. La evidencia revisa el fotograma observado; la salida usa el reloj vigente del servidor. Reconocer avisos no registra salida. Sin reanálisis ni cambios de visitas operativas. Aceptación del usuario pendiente.
