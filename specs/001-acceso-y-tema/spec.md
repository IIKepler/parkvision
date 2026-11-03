# 001 Acceso, administración y tema

Fecha de documentación: 10 de octubre de 2026. **Spec retrospectiva** de código existente, base `089a4d6`; no es una aprobación retroactiva ni autoriza cambios funcionales nuevos. Fuente: solicitudes previas de acceso legible para mayores, uso diurno/nocturno y horario 09:00/21:00; inspección de `accounts`, vistas de configuración y scripts UI.

## Necesidad y alcance

Permitir que administrador y guardia entren al sistema, actúen solo sobre datos autorizados y utilicen una interfaz legible de día/noche. Incluye usuarios, contraseñas, configuración, auditoría y tema. Excluye nuevos roles, registro público, recuperación por correo y certificación de accesibilidad.

## Actores y datos

| Acción | Anónimo | Guardia | Administrador |
|---|---|---|---|
| Login y tema local | Sí | Sí | Sí |
| Cambiar contraseña propia / cerrar sesión | No | Sí | Sí |
| Administrar cuentas y configuración | No | No, incluso por URL directa | Sí, con restricciones de autodesactivación y rol |
| Consultar auditoría | No | Acciones propias | Historial general |

Se mantienen `User`, `LoginThrottle`, `Installation` y `AuditEvent`. Un usuario inactivo pierde acceso; un guardia con flags de superusuario no elude el rol funcional. Fechas de registros siguen la zona del recinto; el tema usa la del equipo. No se muestran ni guardan contraseñas en auditoría.

## Requisitos y aceptación

| ID | Comportamiento existente | Criterios observables |
|---|---|---|
| RF-001-01 | Autenticar y cerrar sesión con controles de seguridad | Credencial válida entra; inválida/inactiva no revela existencia de cuenta; tras 5 fallos aplica bloqueo configurado de 300 s; logout y mutaciones requieren método/CSRF correctos; `next` externo no redirige fuera |
| RF-001-02 | Administrar usuarios solo con rol permitido | Guardia recibe rechazo por URL directa; admin crea/edita sin guardar password en claro; no se autodesactiva ni degrada; desactivación/cambio de rol afecta sesiones existentes |
| RF-001-03 | Persistir configuración y auditoría con visibilidad por rol | Un cambio permitido registra actor y valores admitidos; historial del guardia no incluye acciones ajenas; no se permite modificar/eliminar eventos por vías protegidas de la aplicación |
| RF-001-04 | Conservar acceso legible y operable con teclado | Etiquetas y campos conectados, mostrar/ocultar contraseña, errores enfocados; controles ensayados de al menos 44 px de alto y texto de 16 px; sin desbordamiento a 320 px |
| RF-001-05 | Aplicar tema por horario con elección manual temporal | 08:59:59 oscuro, 09:00 claro, 20:59:59 claro, 21:00 oscuro; cambia sin perder foco/texto; elección manual vence en el siguiente límite; se recupera al volver a la página; funciona con almacenamiento bloqueado |
| RNF-001-01 | Preservar privacidad y contratos de acceso | Rutas, sesión, CSRF, cabeceras privadas y permisos existentes se conservan; ninguna mejora visual amplía acceso ni envía credenciales a servicios externos |

## Compatibilidad y límites

Base compartida por specs 002 y 003. No modificar autenticación para adaptar plantillas del kit SDD. El reloj del equipo debe ser correcto; pestañas suspendidas pueden retrasar el cambio hasta reactivación. Los tests de legibilidad no equivalen a pruebas con adultos mayores ni certificación WCAG.

## Revisión

Comportamientos existentes documentados; aceptación formal de esta especificación pendiente. El horario fue solicitado; la decisión técnica de usar reloj local y vencimiento manual está registrada como tal en D-006, sin inventar confirmación separada. [Plan](plan.md), [tareas](tasks.md), [validación](validation.md).
