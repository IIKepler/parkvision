# Validación 008 · 20 de octubre de 2026

Implementación autorizada con «Sí» después de presentar spec/plan/tareas. Sin aceptación funcional del usuario inferida.

## Ejecución

- 39 pruebas iniciales aprobadas; después de separar personas/vehículos, 40 pruebas aprobadas en 7.327 s contra PostgreSQL aislado. Incluye test_alert_evidence (6), test_parking y test_zones. El mensaje de zona sin muestras es un caso negativo esperado; resultado final OK.
- Acceso privado, fuente/zona deshabilitada, historial de estados frente a sesión actual, geometría/nombre anterior, huecos de muestras, reloj manual no reconstruido, persona separada del vehículo, plantillas y SVG autenticado. Sin sustitución por SQLite.
- scripts/check_alert_evidence_ui.py: seis comprobaciones sintéticas Edge, 1440/390/320, claro/oscuro, sin desbordamiento horizontal; descripción textual y SVG accesible. Capturas runtime/ui/alert-evidence-*.png excluidas de Git. Inspección visual de móvil claro y escritorio oscuro. Prueba de componente, no recorrido autenticado completo en navegador.
- Ruff sobre módulos modificados y runner: correcto. collectstatic: correcto, nuevos recursos preparados. git diff --check focalizado correcto; advertencias de normalización de saltos de línea existentes.
- Inicio de PostgreSQL existente para pruebas tras bloqueo de red del sandbox y timeout fuera de él; no se reinicializó ni migró la base operativa. Base test_parkvision_qa_008_20261020 creada/eliminada por Django. PostgreSQL queda iniciado.

## Límites

Esquema conceptual de plazas, sin cartografía, calibración cenital ni métrica certificada. No elimina cubiertas del video original ni revela interiores ocultos. No evalúa precisión, cobertura física, usabilidad de campo o correspondencia de todas las plazas con videos operativos. En modo manual no se conserva el fotograma del reloj acelerado: estados históricos no verificables. No se reanalizaron videos ni se crearon alertas operativas. Sin migraciones, reinicio de worker, commit o publicación.

Archivos: operations/alert_evidence.py, zone_views.py, parking_views.py, notifications.py; config/urls.py; templates/partials/alert_scene.html y alert_scene.svg; templates/operations/alert_detail.html, parking_alerts.html y parking_evidence.html; static/js/alert_evidence.js y parking.js; static/css/parking.css; operations/tests/test_alert_evidence.py; scripts/check_alert_evidence_ui.py.
