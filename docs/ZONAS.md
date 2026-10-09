# Zonas, alertas y reportes de prueba

## Trabajo sin sitio piloto

Este incremento permite desarrollar y comprobar el flujo con MP4 disponibles. No exige cámaras nuevas ni imágenes de mejor calidad para probar formularios, permisos, reglas y reportes. Eso no permite medir la precisión real de YOLO: iluminación, ángulo, oclusiones y errores de detección siguen sin validarse en terreno.

No se generaron zonas ni alertas ficticias en la base operativa. Los datos sintéticos usados por las pruebas viven en una base separada. El usuario define qué áreas de su MP4 quiere evaluar.

## Uso

1. Iniciar PostgreSQL y `python manage.py runlocal`, con las dependencias actualizadas mediante `python -m pip install -r requirements-vision.txt` y las migraciones aplicadas.
2. En **Zonas > Nueva zona**, seleccionar un MP4. Pausar o desplazar el video, arrastrar un rectángulo sobre el área y ajustar sus porcentajes si hace falta.
3. Asignar nombre y umbral de presencia en segundos. Guardar. Si existe un análisis YOLO completado, su evaluación se pone en cola sin volver a ejecutar inferencia.
4. **Evaluar detecciones** reutiliza el último análisis completado y evita duplicar la evaluación de la misma revisión. Después de un nuevo análisis YOLO, el procesador encola automáticamente sus zonas activas.
5. En **Alertas**, revisar el intervalo del video y confirmar o descartar con una observación. La decisión se audita y no se sobrescribe desde el formulario.
6. En **Reportes**, filtrar por video y exportar el PDF del análisis elegido. Incluye todas sus revisiones de zona visibles, alertas, estado de revisión, modelo, hash, muestreo y limitaciones.

La franja amarilla se retiró de la interfaz; no se cambiaron los controles HTTP/HTTPS ni los permisos. `runlocal` sigue limitado a localhost.

## Regla implementada

Una muestra tiene presencia cuando el centro de al menos una caja de vehículo queda dentro del rectángulo. Se genera una alerta por intervalo continuo cuya duración entre la primera y última muestra positiva alcanza el umbral configurado. Una muestra vacía o un salto superior a 1.75 períodos de muestreo corta el intervalo.

No se rastrea la identidad del vehículo. Dos vehículos sucesivos pueden producir presencia continua. Por ello se llama **presencia prolongada en zona**, no permanencia certificada de un mismo auto. No hay reconocimiento de personas ni patentes.

Los tiempos corresponden al MP4, no a horas reales del recinto. El estado describe el análisis completo, no una ocupación en vivo. Sin detecciones se muestra **Sin detección concluyente**, nunca **Libre**.

## Trazabilidad y permisos

- Administrador: crear/editar/desactivar zonas y solicitar evaluación.
- Administrador y guardia: consultar resultados, revisar alertas y exportar PDF. El guardia solo ve zonas activas de fuentes habilitadas.
- Cada modificación guarda una revisión. Las evaluaciones conservan nombre, rectángulo y umbral originales; el reporte distingue revisiones.
- El administrador puede eliminar una cámara tras confirmar la pérdida permanente del video, análisis, detecciones, zonas, evaluaciones y alertas. Se conserva la auditoría. Desactivarla permite conservar sus datos.
- El procesador calcula reglas por separado del web. Las evaluaciones interrumpidas se reencolan al reiniciarlo; alertas y resultados se guardan juntos en una transacción.
- Reportes privados, con sesión, CSRF y auditoría. No contienen fotogramas ni identificadores biométricos. La descarga está limitada a 200 evaluaciones y 2000 alertas por reporte, con rechazo explícito, nunca truncado silencioso.

## Validación posible ahora

Se pueden comprobar geometría, reglas con detecciones conocidas, interrupciones, permisos, revisión humana y PDF. Las pruebas automatizadas usan videos y detecciones sintéticos y no son una medición del detector. Para el siguiente nivel se requieren anotaciones manuales del MP4 autorizado y, después, pruebas de terreno. RTSP, polígonos arbitrarios, reservas, espacios libres, reglas de horario y reportes agregados permanecen pendientes.
