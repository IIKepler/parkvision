# Validación y pruebas

## ¿Qué se comprobó?

La primera etapa del proyecto se validó principalmente en la parte de administración y seguridad del sistema. Esto incluye:

- acceso al sistema,
- permisos por rol,
- creación y edición de usuarios,
- historial y auditoría,
- funcionamiento base del proyecto con PostgreSQL.

## Resultado general

La parte principal que sí se validó es la base de administración del sistema. Se comprobó que:

- un usuario puede iniciar sesión,
- un administrador puede gestionar usuarios,
- un guardia no puede acceder a funciones de administración,
- los cambios quedan registrados,
- la app funciona con PostgreSQL local.

## Qué sigue pendiente

No se puede decir aún que la parte de visión artificial o cámaras esté validada, porque aún no está implementada. Eso incluye:

- cámaras conectadas,
- detección automática,
- ocupación por visión,
- alertas reales,
- validación humana,
- reportes de operación.

## Importante

La validación actual no mide precisión de modelos ni rendimiento de cámaras. Solo confirma que la base administrativa funciona de manera consistente.

## Recomendación

Para las siguientes etapas, cada prueba debe documentarse con claridad:

- qué equipo se usó,
- qué se observó,
- qué falló o no,
- qué datos fueron reales y cuáles no,
- qué condiciones de luz o video se usaron.

Esto ayuda a mantener una evaluación honesta, útil y clara para todos.
