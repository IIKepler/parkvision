# Validación 001

Inspección documental: 10 de octubre de 2026, base `089a4d6`. **No se volvió a ejecutar la aplicación ni sus suites en esta entrega.** Evidencia funcional histórica: [VALIDACION](../../docs/VALIDACION.md), apartado Tema automático del 8 de octubre, 79 pruebas globales y suites Edge; no son 79 pruebas exclusivas de esta spec.

| Requisito | Evidencia existente | Resultado histórico y límite |
|---|---|---|
| RF-001-01 | [test_access.py](../../accounts/tests/test_access.py): `test_login_throttles_and_recovers`, `test_logout_requires_post_and_records`, `test_login_does_not_redirect_to_external_next` | Incluida en suite aprobada; no auditoría completa de seguridad |
| RF-001-02 | Mismo archivo: `test_guard_cannot_read_or_mutate_administration_even_with_superuser_flags`, `test_deactivation_revokes_open_session_and_preserves_history` | Permisos/sesiones ensayados; no acceso permitido por esconder botones |
| RF-001-03 | Mismo archivo: `test_guard_history_is_scoped_and_has_date_action_filters`, `test_installation_changes_are_persistent_audited_and_timezone_active`, `test_audit_records_original_and_denies_update_delete_in_orm_and_sql` | Datos y auditoría ensayados; no inviolabilidad frente a administrador de base |
| RF-001-04 | [test_login_ui.py](../../accounts/tests/test_login_ui.py): `test_accessible_login_preserves_form_contract`; [check_video_ui.py](../../scripts/check_video_ui.py) | Contrato, teclado y tamaños comprobados previamente; faltan usuarios mayores |
| RF-001-05 | [check_theme_ui.py](../../scripts/check_theme_ui.py); [check_video_ui.py](../../scripts/check_video_ui.py) | Reloj controlado, límites, foco, pestañas y almacenamiento; no certifica reloj físico |
| RNF-001-01 | [test_access.py](../../accounts/tests/test_access.py): `test_csrf_is_required_for_login_logout_and_mutations`, `test_security_headers_and_authenticated_health` | Casos específicos aprobados; no garantía universal de seguridad |

Comandos reproducibles y entorno: [método](../../docs/METODO_SDD.md). Migración/deploy en esta entrega: ninguno. Aceptación formal de spec por usuario: pendiente. Controles de enlaces/IDs y preservación de código: [VALIDACION_SDD](../../docs/VALIDACION_SDD.md).
