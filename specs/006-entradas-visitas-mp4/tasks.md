# Tareas 006

| ID | Requisitos | Paso | Dependencia | Estado / terminado cuando |
|---|---|---|---|---|
| T-006-01 | Todos | Documentar solicitud, reloj MP4, límites y propuesta | Respuestas del usuario | Completada; alcance autorizado con Si/Sigue |
| T-006-02 | RF-006-01/02, RNF-006-01 | Revisar tracking instalado, diseñar datos/migración y casos sintéticos | Aprobar T-006-01 | Completada; 121 pruebas base, ByteTrack local y migración 0011 aditiva |
| T-006-03 | RF-006-02 | Integrar seguimiento y eventos de paso sin duplicados por fotograma | T-006-02 | Completada; casos sintéticos, tracker real con cajas controladas; precisión real pendiente |
| T-006-04 | RF-006-03/04 | Registro de visita, duración, cierre y sesión MP4 compartida | T-006-02 | Completada; servidor/Edge, reloj compartido y referencia visual privada |
| T-006-05 | RF-006-05, RNF-006-01 | Vencimiento, overlay, PDF y eliminación confirmada de dependencias | T-006-03/04 | Completada; avisos deduplicados, revisión separada de salida, rollback probado |
| T-006-06 | Todos | Regresiones, revisión visual, respaldo y cierre documental | T-006-05 | Completada; 135 pruebas, suites UI, PDF, respaldo/0011/reinicio autorizados. Aceptación de campo pendiente |

Conectar cámara piloto queda fuera de estas tareas; conocer marca/modelo y obtener acceso autorizado antes de proponer ese incremento. No eliminar MP4 ni entrenar modelos.
