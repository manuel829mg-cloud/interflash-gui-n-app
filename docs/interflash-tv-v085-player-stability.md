# Inter Flash TV 0.85 — estabilidad del reproductor en vivo

Base: rama feature/interflash-tv-fixed-channels-osd-20261127 (Inter Flash TV 0.84). Esta rama de trabajo es independiente; no modificar interfaz, canales, películas, series, cuentas ni suscripciones.

## Cambios a implementar en el código real del reproductor
- Mantener una sola sesión activa por reproducción; liberar la anterior antes de abrir una nueva.
- Cancelar reintentos pendientes al cambiar de canal, salir o cerrar la aplicación.
- Reconexión acotada con espera progresiva y límite de intentos; detener reintentos ante errores de autorización (401/403) o indicación de bloqueo.
- Evitar recreaciones simultáneas del reproductor y solicitudes duplicadas.
- Comprobar que no haya descargas de VOD ni precargas innecesarias en segundo plano.
- Registrar de forma local y sin credenciales: inicio/cierre de sesión, número de intentos, tipo de error y estado de reproducción.

## Validación obligatoria antes de publicar
- Inspeccionar el código real del reproductor empaquetado en native-v057/source.part*.b64.
- Compilar APK desde esta rama y verificar workflow y artefacto.
- Pruebas con un servidor independiente: reproducción prolongada, cambios rápidos de canal, cortes de red, 401/403, suspensión y reanudación.
- Confirmar que no se abren conexiones duplicadas y que los reintentos son limitados.
- Confirmar visualmente que diseño y funciones no cambian.
- No probar con cuentas del proveedor afectado ni de clientes sin autorización.

Estado: PENDIENTE DE IMPLEMENTACIÓN Y VALIDACIÓN. No declarar APK lista ni bloqueo resuelto.
