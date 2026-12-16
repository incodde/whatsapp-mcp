# Publicación de versiones estables

La unidad de systemd consulta la última versión estable de GitHub aproximadamente cada cinco minutos. La VM inicia la conexión saliente sin credenciales de GitHub. Solo se instala `app.py`. Docker Compose, WAHA, los secretos, el proxy y el propio instalador se administran por separado.

## Publicar

1. Revisa los cambios, incluida la compatibilidad con los datos anteriores. Ejecuta `python3 -m unittest -v test_cakeme test_release`.
2. Actualiza las sumas con `sha256sum app.py docker-compose.yml > SHA256SUMS`. Incluye los archivos revisados en el mismo commit.
3. Crea una release en GitHub con una etiqueta nueva `vMAJOR.MINOR.PATCH`, por ejemplo `v1.0.1`, apuntando al commit revisado. Publícala como versión más reciente (Latest). Los borradores, las versiones preliminares y las etiquetas sin release no activan el despliegue.
4. Comprueba el registro de la unidad y el archivo de estado. Si se publican varias versiones antes de la siguiente comprobación, solo se evalúa la última. Para recuperar código anterior, publica ese código con una versión superior.

La VM verifica el identificador del repositorio, resuelve la etiqueta al commit y valida los archivos descargados. Ejecuta las pruebas de la aplicación en un contenedor temporal sin red, sin credenciales de producción y con permisos limitados. Si cambia el código, conserva la versión previa y recrea únicamente el servicio `bridge`. Ante un fallo de arranque o de salud, restaura la copia anterior. La reversión cubre el código, no cambios de esquema ni efectos externos. No publiques migraciones incompatibles mediante este proceso.

## Administración

Los archivos de servicio y temporizador son plantillas para un host Linux con systemd, Docker Compose y la imagen Python indicada en el instalador ya descargada. El operador debe revisar el código antes de habilitarlo. Quien pueda publicar versiones estables podrá modificar la aplicación con acceso a los datos autorizados de WhatsApp.

Instala el script revisado como `/usr/local/lib/whatsapp-mcp-release/release.py` y ambas unidades en `/etc/systemd/system/`. Adapta `WorkingDirectory` y `MCP_PROJECT` a la instalación existente mediante un archivo local de configuración de la unidad. Si usas otro repositorio, cambia también la URL y el identificador numérico en la copia local del instalador. Comprueba el primer arranque antes de activar el temporizador.

```sh
sudo systemctl daemon-reload
sudo systemctl start whatsapp-mcp-release.service
sudo journalctl -u whatsapp-mcp-release.service -n 25 --no-pager
sudo cat /var/lib/whatsapp-mcp-release/installed.json
sudo systemctl enable --now whatsapp-mcp-release.timer
```

Para pausar las comprobaciones, ejecuta `sudo systemctl disable --now whatsapp-mcp-release.timer`. Si una versión falla y se revierte, corrige el problema y publica una nueva versión con un número superior.
