# 007 Monitoreo de estacionamientos MP4

Revisión 09-11-2026: [012](../012-monitoreo-mosaico/spec.md) propone sustituir la fuente única y RF-007-10/11 en lo relativo al play por defecto e inicio separado. El usuario aclara inicio al reproducir; la implementación de 012 sigue pendiente de aprobación. Se conserva íntegra la historia siguiente, sesiones, modo manual y reglas de estado/tiempo; no se afirma que la sustitución ya esté integrada.

Autorización directa del usuario el 17-10-2026: implementar rediseño sobrio y legible para personas mayores, dibujar manualmente espacios sobre grabaciones existentes, temporizador automático de visitas (dos horas) y alertas internas. Sin mensajes externos ni cámaras en vivo. Conserva 001–006 y sus datos.

- RF-007-01: espacios poligonales editables mediante Zonas, clasificación de visita explícita y límite configurable de 7200 s inicial. No inferir visitas por color o posición.
- RF-007-02: superposición verde Libre estimado, roja Ocupado; Sin observación se informa con texto sin dibujar un contorno de estado. Usar detecciones locales existentes, confirmar cambios durante 2 s ocupado/3 s vacío. Huecos de muestras producen desconocido, nunca libre.
- RF-007-03: sesiones persistidas por fuente, modo Detección MP4 o Prueba manual explícito; ocupación confirmada inicia contador de visita, vacío confirmado cierra. Desconocido conserva permanencia pendiente de revisión.
- RF-007-04: reloj de prueba avanza solo con reproducción, pausa congela; escala 1 o 60 (2 minutos reproducidos = 2 horas). Buscar fotogramas pausa y no cambia el reloj. Reanudar vuelve al cursor guardado. Nueva sesión explícita para repetir; reinicio/recarga no borra alertas. Control de versión rechaza pestañas atrasadas.
- RF-007-05: una alerta persistente por estancia, visible en Monitoreo y panel global; reconocimiento con POST/CSRF; diferencia origen manual y detección. No identifica vehículos ni acredita ocupación de terreno.
- RNF-007-01: permisos del servidor; administrador configura, guardia opera solo fuentes habilitadas; migración aditiva, respaldo antes de aplicar; evitar sobrescribir cambios ajenos.
- RF-007-06: navegación por secciones, controles explícitos de 48 px, tipografía legible, base cálida y azul sobrio, claro/oscuro y móvil sin amontonar fuentes.

Aceptación del usuario y precisión de detección pendientes; verificar reglas temporales, permisos, persistencia, alertas únicas, cambios de configuración, pausa/búsqueda y UI responsive.


Corrección autorizada por revisión del usuario, 17-10-2026: RF-007-07, solo un trazo verde/rojo por plaza evaluada, sin cajas YOLO en la vista normal; diagnóstico explícito separado. RF-007-08, conservar reproductor, lienzo, foco y controles durante creación/sincronización; actualizar solo diferencias, indicador discreto para acciones explícitas, sin navegación documental automática. RF-007-09, accesos de gestión únicamente en menú lateral; retirar duplicados de Monitoreo. Pruebas de navegador medirán solicitudes documentales, identidad de nodos, mutaciones/redimensionamientos y colores del lienzo.

## Corrección de reproducción y accesibilidad · 20-10-2026

Solicitud directa del usuario: play bloqueado y rediseño del panel para personas mayores. RF-007-10: reproducir/pausar la grabación sin crear una sesión; revisar o buscar otro instante no modifica el reloj de monitoreo. Reanudar monitoreo vuelve expresamente al cursor guardado. RF-007-11: acciones grandes con texto claro, estado legible y opciones de simulación cerradas por defecto; iniciar monitoreo automático en una sola acción, errores visibles sin silencio. Mantener sesiones, alertas, foco y permisos. Sin migraciones ni cambio de reglas de detección.

RF-007-12 (20-10-2026), solicitud directa del usuario: configurar límite de visitas con cantidad y unidad Minutos/Horas. Convertir a segundos en servidor, conservar límites existentes y permisos de configuración. Valor inicial 2 horas; entre 1 minuto y 7 días. Sin migración.


RF-007-13 (20-10-2026), aclaración explícita del usuario: «Permitir al guardia cambiar el límite de visitas». Administrador y guardia pueden usar un formulario dedicado de cantidad/unidad para zonas habilitadas de visitas; guardia solo con fuente habilitada. POST/CSRF y actor activo comprobados en servidor, bloqueo y auditoría antes/después. No permite editar geometría, clasificación, nombre u otros campos mediante ese formulario. Cambio aumenta revisión solo si varían los segundos; sesiones anteriores mantienen snapshot y el control existente exige nueva sesión al cambiar configuración. Sin migración ni modificación retroactiva de alertas.

Actualización 09-11-2026: sustitución de presentación/inicio aprobada e implementada mediante 012. RF-007-10/11 conservan su historia; el mosaico activa registro automático compatible al reproducir y deja revisión/manual en detalle. Ver validación 012 para pruebas actuales.
