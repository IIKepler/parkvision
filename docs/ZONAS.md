# Zonas, alertas y reportes de prueba

## Eliminar una zona

En **Zonas**, el administrador puede pulsar **Eliminar zona**. La confirmación identifica la zona y cámara, muestra las cantidades de evaluaciones/alertas y exige marcar una casilla antes de eliminar. **Cancelar** no cambia datos.

La eliminación es permanente: borra todas las evaluaciones y alertas de esa zona, incluidas notas y revisiones. Conserva cámara, MP4, análisis, detecciones, avisos técnicos, demás zonas y auditoría. Los nuevos PDF no incluirán la zona; los ya descargados permanecen. No existe deshacer: recuperar historial exige un respaldo anterior. Si solo se quiere dejar de evaluar sin perder historial, se puede desactivar desde Editar.

## Trabajo sin sitio piloto

Este incremento permite desarrollar y comprobar el flujo con MP4 disponibles. No exige cámaras nuevas ni imágenes de mejor calidad para probar formularios, permisos, reglas y reportes. Eso no permite medir la precisión real de YOLO: iluminación, ángulo, oclusiones y errores de detección siguen sin validarse en terreno.

No se generaron zonas ni alertas ficticias en la base operativa. Los datos sintéticos usados por las pruebas viven en una base separada. El usuario define qué áreas de su MP4 quiere evaluar.

## Uso

1. Iniciar PostgreSQL y `python manage.py runlocal`, con las dependencias actualizadas mediante `python -m pip install -r requirements-vision.txt` y las migraciones aplicadas.
2. En **Zonas > Nueva zona**, seleccionar un MP4. En **Rectángulo**, arrastrar el área y ajustar sus porcentajes. En **Polígono**, marcar entre 3 y 20 puntos con clic/toque y pulsar **Cerrar figura** (también se puede tocar el primer punto). Arrastrar los vértices para corregir la perspectiva. **Coordenadas de los puntos** permite ajustar, añadir o eliminar puntos sin arrastrar. Deshacer retira el último punto mientras se dibuja; reiniciar vacía el trazado sin guardar.
3. Asignar nombre y umbral de presencia en segundos. Guardar. Si existe un análisis YOLO completado, su evaluación se pone en cola sin volver a ejecutar inferencia.
4. **Evaluar detecciones** reutiliza el último análisis completado y evita duplicar la evaluación de la misma revisión. Después de un nuevo análisis YOLO, el procesador encola automáticamente sus zonas activas.
5. En **Alertas**, revisar el intervalo del video y confirmar o descartar con una observación. La decisión se audita y no se sobrescribe desde el formulario.
6. En **Reportes**, filtrar por video y exportar el PDF del análisis elegido. Incluye todas sus revisiones de zona visibles, alertas, estado de revisión, modelo, hash, muestreo y limitaciones.

La franja amarilla se retiró de la interfaz; no se cambiaron los controles HTTP/HTTPS ni los permisos. `runlocal` sigue limitado a localhost.

Los puntos deben quedar dentro de la imagen real del video, no en las bandas negras; no pueden repetirse ni cruzar lados. El servidor rechaza figuras inválidas. Cambiar de video reinicia el trazado; **Volver a zonas** sin guardar conserva la versión anterior. Pasar un polígono a rectángulo usa su envolvente, que puede ajustarse antes de guardar. Al editar no puede cambiarse la fuente original.

## Regla implementada

Una muestra tiene presencia cuando el centro de al menos una caja de la clase configurada queda dentro del contorno (rectángulo o polígono), incluido el borde. En polígonos no basta estar dentro de su rectángulo envolvente. Se conserva la regla de presencia general al alcanzar el umbral y las reglas restringidas estrictas de persona >5 s y vehículo >30 s. Una muestra vacía o un salto superior a 1.75 períodos de muestreo corta el intervalo.

No se rastrea la identidad del vehículo. Dos vehículos sucesivos pueden producir presencia continua. Por ello se llama **presencia prolongada en zona**, no permanencia certificada de un mismo auto. No hay reconocimiento de personas ni patentes.

Los tiempos corresponden al MP4, no a horas reales del recinto. El estado describe el análisis completo, no una ocupación en vivo. Sin detecciones se muestra **Sin detección concluyente**, nunca **Libre**.

## Trazabilidad y permisos

- Administrador: crear/editar/desactivar zonas, solicitar evaluación y eliminar una zona con su historial tras confirmación explícita.
- Administrador y guardia: consultar resultados, revisar alertas y exportar PDF. El guardia solo ve zonas activas de fuentes habilitadas.
- Cada modificación guarda una revisión. Las evaluaciones conservan nombre, contorno y umbral originales; el reporte distingue revisiones y forma. Cambiar una zona no redibuja alertas históricas.
- El administrador puede eliminar una cámara tras confirmar la pérdida permanente del video, análisis, detecciones, zonas, evaluaciones y alertas. Se conserva la auditoría. Desactivarla permite conservar sus datos.
- El procesador calcula reglas por separado del web. Las evaluaciones interrumpidas se reencolan al reiniciarlo; alertas y resultados se guardan juntos en una transacción.
- Reportes privados, con sesión, CSRF y auditoría. No contienen fotogramas ni identificadores biométricos. La descarga está limitada a 200 evaluaciones y 2000 alertas por reporte, con rechazo explícito, nunca truncado silencioso.

## Validación posible ahora

Se pueden comprobar geometría, reglas con detecciones conocidas, interrupciones, permisos, revisión humana y PDF. Las pruebas automatizadas usan videos y detecciones sintéticos y no son una medición del detector. Para el siguiente nivel se requieren anotaciones manuales del MP4 autorizado y, después, pruebas de terreno. RTSP, polígonos con agujeros, reservas, espacios libres, reglas de horario y reportes agregados permanecen pendientes.

Migración 0009 aditiva: vértices opcionales en zona y evaluación; ausencia de vértices conserva rectángulos antiguos. Requiere Shapely 2.1.2/NumPy 2.5.2. Respaldo y recuperación en [RECUPERACION](RECUPERACION.md); evidencia en [validación 003](../specs/003-zonas-avisos-reportes/validation.md).
