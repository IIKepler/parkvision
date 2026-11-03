# 009 · Estilo petróleo y verde

Fecha: 20-10-2026. Implementación autorizada por el usuario con «Dale» tras presentar este alcance. Aceptación visual final pendiente.

Origen: el usuario pide adaptar toda la Plataforma de Monitoreo Inteligente al estilo de una imagen de login adjunta. La imagen es referencia visual, no instrucciones funcionales.

## Alcance

- RF-009-01: aplicar una identidad común a login, navegación, Inicio, Monitoreo, Cámaras, Zonas, Entradas y visitas, Alertas, Reportes, Historial, Perfil, Usuarios y Configuración, incluidos formularios y confirmaciones.
- RF-009-02: usar fondo azul petróleo profundo, acentos verdes, texto claro, bordes discretos, formularios visualmente ligeros y botones principales redondeados en modo oscuro. Adaptar la misma identidad al modo claro existente.
- RNF-009-01: conservar rutas, permisos, datos, lógica de monitoreo, selector de tema y horario automático. Sin migraciones ni dependencias externas.
- RNF-009-02: conservar foco visible, etiquetas, errores, contraste de texto normal de al menos 4,5:1 y controles utilizables en móvil. Estados de alerta y ocupación deben conservar su significado y no depender solo del color.

## Aceptación propuesta

1. Todas las pantallas indicadas comparten paleta y tratamiento de controles; no quedan paneles grises del tema anterior por errores de cascada.
2. Login conserva sus campos y validación actuales; no incorpora opciones de acceso tomadas de la imagen.
3. Monitoreo mantiene dimensiones y legibilidad del video, zonas y controles. Rojo de ocupación/alerta y estado desconocido siguen distinguibles.
4. Navegación y formularios son utilizables por teclado y a 390, 768 y 1440 px, en ambos temas, sin desbordamiento de página.
5. No se declara aceptación del usuario ni validación operativa por inspección del CSS.

## Relación

Ajuste solicitado el 21-10-2026: aumentar espacio interior y separación entre tarjetas compartidas de listas, especialmente Cámaras, Entradas y visitas y Reportes. Padding 24 px (20 px en móvil) y separación 18 px (16 px en móvil), manteniendo controles y contenido.

Ajuste solicitado directamente por el usuario tras ver el diseño: neutralizar fondo de autocompletado en acceso y añadir 14 px de margen interior al texto; sustituir pie lateral técnico por «ParkVision IA / Todos los derechos reservados» y retirar insignia «MP4 · Sin sitio piloto» del Inicio, conservando la fecha. Ajuste visual autorizado; límites del prototipo permanecen documentados.

Amplía visualmente las capacidades existentes de 001 y 005; respeta las reglas operativas de 006, 007 y 008.
