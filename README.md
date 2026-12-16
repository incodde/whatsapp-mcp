# WhatsApp MCP · Cake-Me

Servidor privado para conectar ChatGPT con WhatsApp mediante WAHA. Basado en [ohld/whatsapp-mcp-chatgpt-dot](https://github.com/ohld/whatsapp-mcp-chatgpt-dot) bajo licencia MIT. La primera importación conserva los archivos desplegados el 16 de diciembre de 2026. El repositorio no despliega cambios automáticamente.

## Qué incluye

- Conversaciones individuales y de grupo, con identificación del participante cuando WAHA lo proporciona. El comodín excluye estados y canales.
- Lectura paginada de conversaciones y mensajes. Usar el valor de `nextOffset` como `offset` hasta recibir `null`.
- Consultas de conversaciones recientes en vivo y de un catálogo fijo para los filtros `all` y `archived`.
- Envíos con clave de idempotencia, restricciones por conversación y límite en una ventana móvil de 24 horas.

## Comprobar la copia

Desde la raíz, con Python 3.12 y su biblioteca estándar, ejecutar las pruebas sin conectar WhatsApp ni enviar mensajes.

```sh
python3 -m unittest -v test_cakeme
sha256sum -c SHA256SUMS
```

Las sumas identifican la versión inicial de los dos archivos de producción. Actualizarlas solo cuando se documente una nueva versión de referencia.

## Configuración y recuperación

El piloto usa el proyecto de Compose `cakemepilot` en `/opt/cakeme`. El servicio `bridge` monta `app.py` en modo de solo lectura. WAHA y el servidor conservan sus datos en volúmenes externos al repositorio. Antes de recuperar una instalación, comprobar el nombre del proyecto y la disponibilidad de los volúmenes originales. No sobrescribir el archivo `.env` del piloto ni eliminar sus volúmenes.

En el piloto se verificaron `SEND_ENABLED=true`, `SEND_NEW_CHATS=false`, `SEND_DAILY_CAP=300` y `RETENTION_DAYS=1`. El valor por defecto de Compose para el límite es 30. El ejemplo mantiene 300 y desactiva los envíos. No contiene permisos de acceso a chats reales.

Para una instancia aislada, copiar `.env.example` a un archivo local `.env` con permisos restringidos. Definir el origen HTTPS y generar secretos independientes. Usar SHA-256 hexadecimal de la contraseña del titular y el prefijo `sha512:` seguido de SHA-512 hexadecimal de la clave de WAHA en `WAHA_API_KEY_HASH`. Completar la clave HMAC y la contraseña del panel. Revisar las listas de chats antes de habilitar datos reales. Validar con `docker compose config --quiet`.

`Caddyfile.example` reproduce las rutas del proxy con un dominio ficticio. El punto de conexión es `/mcp`. Mantener el panel de WAHA en localhost y las rutas internas de salud y webhooks fuera del acceso público.

**El código por sí solo no recupera la sesión ni el historial.** La consulta de archivados y de todo el catálogo lee `/data/history-catalog.json` del volumen privado. La función de construcción del catálogo requiere `/data/archive-index.json`. En una instalación sin esos datos, usar `scope=recent`. Mantener ambos archivos, la base de datos, las sesiones, los mensajes, los registros y las credenciales fuera de Git.
