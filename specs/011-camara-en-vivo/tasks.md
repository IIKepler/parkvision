# Tareas 011

## Seguimiento vigente · 09-11-2026

Autorización conjunta 012 + 011 recibida con «Si». T-011-01 documentación aprobada; T-011-02 contrato MJPEG y prueba sintética completados, subpaso Android pendiente; T-011-03 modelos/migraciones con recuperación completados; T-011-04 worker/estados/exclusión implementados y probados; T-011-05 interfaz/zonas/roles comprobados con fixture; T-011-06 avisos/estancias/huecos probados; T-011-07 pruebas automáticas coordinadas con 012, prueba física/rendimiento/usabilidad pendientes; T-011-08 documentación y uso disponibles, aceptación y cierre físico pendientes. [Evidencia](../012-monitoreo-mosaico/validation.md). Las propuestas inferiores conservan su fecha y no anulan la aprobación vigente.

## Secuencia propuesta actual · 09-11-2026

Coordinación con [tareas 012](../012-monitoreo-mosaico/tasks.md), pendiente de una aprobación del alcance conjunto. Las dependencias del cuadro del 27-10 que sigue se conservan como historia y quedarán sustituidas así tras aprobación: T-011-02 se divide en compatibilidad de captura con MJPEG sintético (habilita T-011-03) y ensayo de Android real (T-012-09, obligatorio para cierre). T-011-03 a 06 mantienen su orden técnico; T-011-07/08 se coordinan con T-012-07 a 10. El dispositivo no bloquea el mosaico, Visitas ni pruebas deterministas. Ninguna tarea de implementación fue ejecutada en esta revisión.

## Secuencia histórica · 27-10-2026

Estado común de T-011-02 a 08: **propuestas; ejecución pendiente de presentar alcance y recibir continuar después del cuadro comparativo**. No ejecutar migraciones, servicios, instalación ni pruebas de dispositivo ahora.

| ID | Requisito | Dependencia | Archivos previstos | Terminado cuando |
|---|---|---|---|---|
| T-011-01 | Todos | Ninguna | spec/plan/tasks/validation/tour, índices y seguimiento | Revisión estática y propuesta documentadas; completada 27-10-2026 |
| T-011-02 | RF-011-02/03, RNF-011-02 | Continuar autorizado, app/endpoint local disponibles | live_capture, prueba privada | Imagen cambiante Android recibida, timeout y corte probados; compatibilidad documentada sin secretos |
| T-011-03 | RF-011-02/04/06/07, RNF-011-03 | T-011-02 | models, migración, live_forms, tests | Modelos, restricciones y permisos probados en PostgreSQL aislado; respaldo/restauración antes de operativa |
| T-011-04 | RF-011-05/06/08, RNF-011-01 | T-011-03 | live_monitor, comando, analyze_videos, runlocal, tests | Estado incremental, caducidad, reconexión, exclusión GPU y supervisor comprobados sin inferencia web |
| T-011-05 | RF-011-01/02/03/04, RNF-011-04 | T-011-04 | live_views, rutas, plantillas, JS/CSS, tests | Secciones y editor funcionan con ambos roles; comandos/versiones y caché privada protegidos |
| T-011-06 | RF-011-06/07/08 | T-011-05 | notifications, historial, tests | Un aviso por estancia, huecos visibles y reconocimiento auditado; navegador cerrado no detiene worker |
| T-011-07 | Todos | T-011-06 | tests/test_live*, scripts/check_live_ui.py, validation | Pruebas PostgreSQL, regresiones MP4 y revisión UI aprobadas; Android/maqueta ensayados con resultados reales y limitaciones |
| T-011-08 | Todos | T-011-07 | Manual, README, ALCANCE, ARQUITECTURA, TRAZABILIDAD, ESTADO, guía | Entrega fiel a evidencia y tour preparado; aceptación del usuario registrada solo cuando ocurra |

No iniciar entrenamiento ni cambiar pesos para resolver juguetes dentro de estas tareas. Si falla la detección real, registrar impedimento concreto y solicitar decisión de alcance, conservando señal real como capacidad independiente.
