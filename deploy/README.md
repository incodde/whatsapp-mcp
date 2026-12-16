# Deploy stable releases

This optional updater checks the latest public GitHub release about every five minutes. It installs only `app.py`. The Compose file, WAHA, credentials, proxy and updater itself stay under the server operator's control. Ordinary commits, draft releases, prereleases and tags without a release do not deploy.

> [!WARNING]
> Anyone who can publish a stable release to the configured repository can change the application that accesses your WhatsApp data. Review the updater and the repository's publishing permissions before enabling it. For independent deployments, use a repository you control.

## Publish an update

1. Review the code for compatibility with the current database. Run `python3 -m unittest -v test_bridge test_setup test_release`.
2. Run `sha256sum app.py docker-compose.yml > SHA256SUMS`. Commit the updated checksums with the reviewed files.
3. Create a GitHub release on that commit. Use a new, higher version such as `v1.0.1` in `vMAJOR.MINOR.PATCH` format. Publish it as **Latest**.
4. Check the service log and installed version on the host. If multiple versions appear between checks, only the latest is evaluated.

The updater checks the numeric repository ID, resolves the tag to a commit and verifies the downloaded files. It runs the bridge tests in a temporary container with no network or production credentials. When the application changes, it backs up the old file and recreates only the bridge. If startup or health checks fail, it restores the prior code. Database migrations and external effects are outside the rollback process.

## Set up the updater

Use a systemd host with Docker Compose, Python 3 and the pinned bridge image already downloaded. Complete the [initial setup](../README.md) first. Check the current Compose project name with `sudo docker compose ls`. Preserve the exact project name and working directory to keep the same volumes.

1. Review `deploy/release.py`. To use your own public repository, change both `API` and `REPO_ID` in your local copy.
2. Set `WorkingDirectory` and `MCP_PROJECT` in the service template to the absolute path and project name of the existing deployment. Keep the service file and installed script writable only by trusted administrators.
3. From the repository root, install the reviewed files and verify the first run.

```sh
sudo install -D -m 0644 deploy/release.py /usr/local/lib/whatsapp-mcp-release/release.py
sudo install -m 0644 deploy/whatsapp-mcp-release.service deploy/whatsapp-mcp-release.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl start whatsapp-mcp-release.service
sudo journalctl -u whatsapp-mcp-release.service -n 25 --no-pager
sudo cat /var/lib/whatsapp-mcp-release/installed.json
```

The first run evaluates the latest stable release, which may differ from the code on the main branch. Enable the timer only after confirming the expected commit.

```sh
sudo systemctl enable --now whatsapp-mcp-release.timer
sudo systemctl list-timers whatsapp-mcp-release.timer
```

To pause updates, run `sudo systemctl disable --now whatsapp-mcp-release.timer`. To restore a previous version after a completed deployment, publish its code with a higher version number. After automatic rollback, fix the problem and publish a new version.
