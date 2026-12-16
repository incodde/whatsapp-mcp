# WhatsApp MCP · Cake-Me

Conecta WhatsApp con ChatGPT mediante un servidor MCP autohospedado. El servidor usa Python 3.12, SQLite y WAHA. Permite consultar mensajes, identificar a los participantes de un grupo y enviar respuestas desde una cuenta vinculada.

## Funciones

| Herramienta | Uso |
| --- | --- |
| `whatsapp_status` | Consultar la sesión y los permisos de envío. |
| `whatsapp_recent_chats` | Listar conversaciones recientes y consultar un catálogo histórico local. |
| `whatsapp_read_chat` | Leer mensajes por páginas con el nombre y el identificador de cada participante disponible. |
| `whatsapp_get_message` | Recuperar un mensaje almacenado por su identificador. |
| `whatsapp_resolve_phone` | Comprobar un número internacional permitido sin enviar mensajes. |
| `whatsapp_send_message` | Enviar una respuesta con una clave de idempotencia. |

El servidor admite eventos MCP para mensajes entrantes y cambios de conexión. El permiso comodín incluye grupos e individuales y excluye estados y canales. Cada token OAuth válido tiene acceso a los chats autorizados de la misma cuenta.

## Instalación

Se necesita Docker Compose, un dominio HTTPS y acceso a WhatsApp para vincular un dispositivo. La conexión utiliza un cliente de terceros. Evalúa las condiciones de uso y el tratamiento de los datos antes de vincular tu cuenta.

1. Copia `.env.example` a `.env` en una instalación nueva. Limita la lectura al responsable del servicio.
2. Configura `PUBLIC_URL` con el origen HTTPS sin barra final. Guarda el SHA-256 hexadecimal de la contraseña del titular en `OWNER_PASSWORD_SHA256`. Usa claves aleatorias independientes para `WAHA_API_KEY`, `WAHA_WEBHOOK_HMAC` y `WAHA_DASHBOARD_PASSWORD`. Para `WAHA_API_KEY_HASH`, usa el prefijo `sha512:` seguido del hash SHA-512 hexadecimal de la clave de WAHA.
3. Revisa los permisos. La plantilla solo permite un chat de prueba y desactiva los envíos. Configura `ALLOWED_CHATS` y `SEND_CHATS` con identificadores separados por comas. Activa `SEND_ENABLED` solo si quieres permitir envíos. El límite `SEND_DAILY_CAP` se aplica sobre las últimas 24 horas.
4. Adapta `Caddyfile.example` al dominio elegido. Mantén el panel WAHA y las rutas internas fuera del acceso público.
5. Valida la configuración, inicia los servicios y crea la sesión.

```sh
docker compose config --quiet
docker compose up -d
docker compose exec bridge python /app/app.py setup-session
```

6. Abre el panel en `http://127.0.0.1:3000/dashboard` mediante un túnel SSH. Escanea el código QR desde Dispositivos vinculados de WhatsApp. Conecta el cliente MCP a `https://mcp.example.com/mcp` con OAuth, sustituyendo el dominio.

## Historial y privacidad

Usa `scope=recent` en instalaciones nuevas. Continúa con `nextOffset` como valor de `offset` hasta que sea nulo. Si llegan mensajes durante la consulta, elimina duplicados por identificador.

Los filtros `all` y `archived` necesitan un catálogo privado previo en `/data/history-catalog.json`. El servidor no lo genera automáticamente. El índice de archivados, los mensajes, los volúmenes de sesión y las credenciales se mantienen fuera del repositorio. Usa copias de seguridad privadas para recuperar una instalación.

## Pruebas y publicación

```sh
python3 -m unittest -v test_cakeme test_release
sha256sum -c SHA256SUMS
```

Consulta la [guía de despliegue](deploy/README.md) para publicar versiones estables. Una actualización de la rama principal no cambia el servicio en producción.

[Licencia MIT](LICENSE)
