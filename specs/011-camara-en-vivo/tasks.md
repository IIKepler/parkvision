# Tareas 011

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
