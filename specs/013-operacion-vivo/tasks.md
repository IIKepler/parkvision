# Tareas 013

T-013-09 · Capa visual azul y gris autorizada al retomar con «Comenzemos» el 15-11-2026. modern.css tras identity.css, paleta día/noche, navegación y controles. Implementada, comprobación de navegador en curso. Esta tarea visual precede a las migraciones de operación.

| Tarea | Requisitos | Dependencia | Resultado verificable |
|---|---|---|---|
| T-013-01 | Todos | Solicitud | Spec, plan y alcance revisables. Propuesta preparada. |
| T-013-02 | 02, 04, 05 | Aprobación y decisiones | Cantidad de fuentes, turnos y contrato del transporte definidos. |
| T-013-03 | 03, 04, 05, RNF | 02 | Migraciones compatibles y recuperación ensayada en PostgreSQL. |
| T-013-04 | 01, 03, 08 | 03 | Flujo del guardia y pruebas de reloj, ficha y revisión. |
| T-013-05 | 02, 04, 05 | 03 | Cámaras y turnos operativos, SMS simulado deduplicado. |
| T-013-06 | 06 | 04, 05 | Inventario, respaldo recuperable y borrado selectivo ensayado. |
| T-013-07 | 07 | 06 | Retirada de código obsoleto con dependencias comprobadas. |
| T-013-08 | Todos | 04–07 | Regresión, navegador, documentación y límites de campo. |

Estado inicial del 13-11-2026: T-013-02 a 08 pendientes. Las autorizaciones y resultados posteriores se registran a continuación por tarea. La documentación de una capacidad pendiente conserva ese estado.

T-013-10: primera simplificación de navegación implementada el 15-11-2026; cámara de Visitas en un clic, accesos operativos y menú de configuración por rol. 5 pruebas y recorrido Edge aprobados. Integración de visitas vivas y revisión corregible pendientes.

T-013-11: tarjeta compacta y revisión corregible, autorizada con Sigue. Reutiliza AuditEvent append-only para decisiones, sin migración. Implementación y pruebas en curso.

T-013-06 completada para el inventario MP4 del 15-11-2026 por solicitud prioritaria explícita. Respaldo restaurado y archivos copiados/verificados, borrado operativo y conteos cero. T-013-07 (retiro de código) sigue pendiente. Acceso inicial a celular habilitado, conexión física pendiente de IP/ruta.

T-013-12 completada para corrección de código y UI: archivo bloqueado Windows, relevo sin blancos, controles normales de cámara. 38 pruebas y QA de continuidad aprobadas. Ensayo físico pendiente de servidor Android accesible. Solicitud directa del usuario tras caída y parpadeo.

T-013-13 completada: vista previa más fluida, regresión de continuidad aprobada y web actualizada. Rendimiento físico del Android depende de la fuente y red; inferencia conserva su cadencia.

T-013-14 completada: separar publicación visual e inferencia tras aclaración del usuario, privacidad/frescura de vista previa y reanudación de mantenimiento que conserva plazos. 41 pruebas y QA aprobado. Procesador y web recargados, cámara detenida por estado previo, medición física pendiente de activación.

T-013-15 propuesta el 16-11-2026: RF-013-09, detección general sin plazas y resumen visible de personas/vehículos. Dependencia: aprobación del alcance presentado. Aceptación: iniciar sin zona, ver clases detectadas, distinguir cero de falta de observación, caducidad y ausencia de nuevas alertas generales. Implementación pendiente.

T-013-16 autorizada el 16-11-2026: RF-013-10, Inicio visual con texto mínimo. Aceptación: indicadores legibles, estados diferenciados además de color, desconocido preservado, porcentajes sin observaciones sin cifra inventada y permisos por rol. Implementación en curso.

T-013-16 completada para Inicio: dashboard visual y texto mínimo, regresión de 36 pruebas y QA de 16 capturas aprobados. Aceptación visual del usuario pendiente. Otros apartados se revisan posteriormente.

## T-013-17 · autorizada 16-11-2026

- [x] RF-013-11: tablas aditivas, formulario/servicio y ocultación por rol/plazo.
- [x] Registro/estado/salida en Visitas, reloj y privacidad offline; preservar URLs históricas.
- [x] Alertas/revisiones y métricas sin datos personales; worker independiente de cámara.
- [x] Pruebas PostgreSQL y navegador; respaldo/restauración y aplicación comprobada.
- [x] Actualizar trazabilidad, decisiones, uso y límites. Aceptación final del usuario pendiente.

## T-013-18 · autorizada por solicitud directa 16-11-2026

- [x] RF-013-12: tarjeta de visitas en curso; retirar tres atajos de Inicio.
- [x] Verificar conteo y diseño; actualizar documentación.

## T-013-19 · aprobada 16-11-2026

- [x] RF-013-13: tabla/adaptador espacial y permisos/validación/API.
- [x] Plano SVG, edición administrativa e integración Monitoreo; retirar menú Cámaras/Zonas.
- [x] Pruebas backend/Edge, respaldo restaurado y despliegue sin alterar históricos.
- [x] Documentación de uso, decisiones, evidencia y reversión.

## T-013-20 · autorizada 16-11-2026

- [ ] RF-013-14/09: Monitoreo solo cámaras y detecciones sin plazas; Plazas administrativo y mapa automático Inicio.
- [ ] Borrado confirmado por zona y reinicio zonal explícito tras respaldo restaurado.
- [ ] Pruebas, despliegue, trazabilidad y guía; aceptación del usuario pendiente.

## T-013-21 · autorizada por solicitud directa 18-11-2026

- [x] RF-013-15: título «Alertas» y retirar los tres textos indicados en visitas manuales; conservar controles/fecha. Ampliación: quitar enlace lateral Alertas, conservar acceso superior.
- [x] Comprobar presentación y regresión pertinente; registrar evidencia y trazabilidad. Aceptación visual del usuario pendiente.

## T-013-22 · autorizada por solicitud directa 18-11-2026

- [x] RF-013-16: mostrar mapa en Plazas sin cámara ni controles de análisis; conexión/configuración en Monitoreo.
- [x] Verificar estados, permisos y presentación; actualizar uso, trazabilidad y estado.

Ampliación T-013-22, autorizada por respuesta explícita:
- [x] Persistencia espacial independiente de cámara y migración compatible; POST administrativo validado/versionado.
- [x] Crear/seleccionar/mover/editar plazas sobre el mapa; consulta compartida Inicio, sin cámara en Plazas.
- [x] Pruebas PostgreSQL/Edge, recuperación comparada y aplicación local; documentación y límites. Aceptación visual del usuario pendiente.

## T-013-23 · autorizada por solicitud directa 18-11-2026

- [x] RF-013-17: forma con cuatro vértices persistentes, validación y migración compatible.
- [x] Tiradores independientes, teclado y edición sin %; conservar movimiento, giro y cancelación.
- [x] Pruebas PostgreSQL/Edge, respaldo/restauración comparada, aplicación local y documentación. Aceptación visual del usuario pendiente.

## T-013-24 · autorizada por solicitud directa 18-11-2026

- [x] RF-013-18: ocultar panel numérico y conservar edición visual/guardado.
- [x] Verificación UI proporcional y documentación; recarga de web local. Aceptación visual pendiente.

## T-013-25 · autorizada por solicitud directa 18-11-2026

- [x] RF-013-19: despacho fluido sin cola acumulada y recuadros automáticos sincronizados; retirar botón.
- [x] Pruebas PostgreSQL/scheduler y UI sintética de continuidad, correspondencia y caducidad.
- [x] Recargar web/worker conservando servicio y documentar evidencia/límites. Ensayo físico y aceptación visual pendientes.

## T-013-26 · Autorizada por solicitud directa del 25-11-2026

RF-013-20. Integrar las tres vistas en la ruta de Monitoreo, adaptar los campos y el mosaico, verificar permisos y probar el comportamiento con señales sintéticas.

## T-013-27 · Solicitud directa del 25-11-2026

RF-013-21. Integrar «Añadir cámara», habilitar el cuarto canal, comprobar el alta individual y desplegar la migración compatible.

## T-013-28 · Análisis simultáneo solicitado el 08-12-2026

RF-013-22. Integrar el reparto del detector, la publicación por revisión y los recuadros y conteos por tarjeta. Verificar las cuatro entradas, desconexión, reconexión y caducidad.

## T-013-29 · Servicio ONNX independiente · 10-12-2026

RF-013-23. Exportar y empaquetar YOLO26s, integrar el cliente de inferencia en vivo y probar el servicio con cuatro fuentes. Evidencia en [validación](validation.md).

T-013-30 · RF-013-24. Medir GET, imágenes distintas y detecciones con cuatro fuentes, validar caducidad y desconexión independiente.

T-013-31 · RF-013-25. Calcular el máximo vigente para administración, mostrarlo con su criterio y verificar duplicados, pérdida de señal, cero y permisos.

T-013-32 · RF-013-26. Preparar runtime web y modelo privado, implementar despacho y cliente, comprobar detección real en navegador y regresión de otros modos.

T-013-33 · RF-013-27. Sobre T-013-32, acordar referencias de imagen, integrar los lectores y medir tráfico con Edge y PostgreSQL locales.

T-013-34 · RF-013-28. Sobre T-013-33, migración y casilla Vertical por fuente, normalización y pruebas de zonas.

T-013-35 · RF-013-29. Sobre T-013-33, separar video y observaciones, verificar recuperación y medir la cadencia local con dos y tres canales.

T-013-36 · RF-013-30. Corregir vigencia y cobertura de cámaras en Inicio. Verificar ambos roles con PostgreSQL y las transiciones de red en Edge.

T-013-37 · RF-013-31. Implementar la vista de maqueta, comprobar los códigos y estados en PostgreSQL y verificar el plano en Edge antes de activarlo en local.
