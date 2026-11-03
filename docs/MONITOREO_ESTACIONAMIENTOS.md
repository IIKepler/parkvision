# Monitoreo de espacios sobre MP4

Incremento 007, 17 de octubre de 2026. No usa cámaras en vivo ni envía mensajes externos. Mantiene Entradas y visitas (006) como flujo independiente; sus registros manuales no se convierten en permanencias automáticas de plazas.

## Preparación

En **Zonas**, el administrador puede editar los contornos existentes o dibujar otros sobre el video. Marcar **Espacio de estacionamiento** para incluirlo en Monitoreo. Marcar **Uso de visitas** solo cuando se conozca esa clasificación; el límite inicial es **7200 segundos (dos horas)**. Las entradas no pueden ser plazas de visitas. Guardar una configuración nueva exige iniciar otra sesión de monitoreo, para conservar el significado de los registros anteriores.

Se trazaron 41 contornos manuales: 18 en Prueba (vista superior), 13 en Prueba2 (escena digital) y cinco en cada una de las dos grabaciones de Cámara 02 (Prueba3/Prueba4). Prueba5 muestra portería: no se inventaron plazas. Los límites de perspectiva son aproximados, con plazas parcialmente visibles etiquetadas; ajustar con el editor antes de usar como evidencia. Las bandas negras incrustadas forman parte del fotograma y las coordenadas se guardan respecto del archivo completo. Se excluyó la franja rayada de acceso de la vista superior. Ninguna plaza fue clasificada como visitas sin confirmación.

## Revisar detecciones

1. Abrir **Monitoreo**, seleccionar la cámara y pulsar **Mostrar cámara**.
2. Elegir **Detección del MP4** y **Crear sesión nueva**. Usa el análisis local completado más reciente; no ejecuta YOLO en el servidor web ni descarga modelos.
3. Pulsar **Continuar desde posición guardada**. Las detecciones de vehículos dentro del polígono confirman ocupado tras dos segundos continuos; muestras válidas sin vehículo confirman libre estimado tras tres segundos. Un hueco de muestras produce **Sin observación**, informado en la lista sin dibujar un contorno de estado. El centro de la caja determina la pertenencia, como en las zonas existentes.
4. En una plaza configurada como visitas, la ocupación confirmada inicia el tiempo. Vacío confirmado cierra la permanencia. Un estado desconocido conserva la permanencia pendiente y puede alcanzar su plazo: requiere revisión, no prueba presencia actual.

La escala de detección siempre es normal. Son observaciones estimadas, sin precisión medida en un piloto. Oclusiones, cajas de vehículos en circulación y plazas parciales pueden producir errores; revisar el video antes de actuar. No hay identidad de vehículo ni reconocimiento de patentes.

## Ensayar plazos con clips cortos

Elegir **Prueba manual de entradas y salidas**, escala **2 min de video = 2 horas**, y crear sesión. Los botones **Simular entrada**, **Simular salida** y **Sin observación** aparecen solo en ese modo. Una entrada simulada en una plaza de visitas inicia su contador. Reproducir avanza el reloj de sesión 60 segundos por segundo de video; pausa lo congela. **Repetir prueba manual** permite acumular tiempo aunque el archivo termine antes de dos minutos. El plazo configurado permanece en dos horas; la escala acelera únicamente el ensayo.

Buscar un fotograma pausa la sesión y no cambia el contador. **Continuar** vuelve al cursor guardado. Recargar conserva la sesión y exige reanudar explícitamente. Una sesión nueva conserva las alertas anteriores. Si dos pestañas intentan controlar la sesión, la versión atrasada se detiene y recarga el estado compartido. Saltos inesperados mayores de diez segundos se rechazan; usar Continuar para recuperar la sincronización.

## Alertas

Al alcanzar el plazo se guarda una alerta única por permanencia. Aparece debajo de los espacios y en **Avisos**, también al visitar otras páginas con la aplicación abierta. **Plazos de estacionamiento** conserva el historial y permite reconocer el aviso con el usuario responsable. Reconocer no registra salida. Cada alerta identifica su origen (prueba manual o detección), cámara, espacio y sesión.

El reloj depende de la reproducción en Monitoreo: no continúa con la página cerrada, sin conexión o sin sincronización. Una alerta ya guardada sí se conserva. Los PDF anteriores siguen cubriendo sus módulos existentes; las sesiones automáticas de plazas se consultan en su pantalla y no se añaden al PDF de entradas.

Los polígonos, sesiones y alertas se guardan localmente en PostgreSQL. No se publican grabaciones, modelos, capturas, bases ni respaldos en Git.


## Ajustes de visualización tras revisión del usuario

La vista normal dibuja un solo borde verde (libre estimado) o rojo (ocupado). Una plaza sin evaluar no se colorea como libre ni recibe un borde blanco/gris. Las líneas pintadas que ya pertenecen al video no son contornos de la aplicación. Las cajas YOLO se activan solo como diagnóstico dentro de Herramientas de análisis local y se ocultan al cerrar ese apartado.

La gestión de cámaras, zonas y entradas se mantiene en el menú lateral, sin accesos repetidos en Monitoreo. El panel se denomina Control del monitoreo. Crear una sesión y sincronizar sus tiempos actualiza solo los datos que cambian, conservando el reproductor, los controles y las alertas existentes. La sincronización periódica no deshabilita los botones ni redimensiona continuamente el lienzo.
