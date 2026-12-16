# Basalt Qwen4-35B-A3B

[Tiếng Việt](README.vi.md) · **English**

Run Qwen4-35B-A3B locally on an NVIDIA GPU. The installer picks the Basalt build and model for the first GPU listed by `nvidia-smi`, then configures the launcher for its VRAM. Use the web dashboard, chat from a terminal, or connect an API client.

[Windows](#windows) · [Ubuntu](#ubuntu) · [Cloudflare](#cloudflare) · [Auto Update](#update) · [API](#api) · [Troubleshooting](#troubleshooting)

## Before you install

- Use Windows 10/11 x64 or Ubuntu 24.04 x86-64 with an NVIDIA R580 or newer driver for CUDA 13. Run `nvidia-smi` to check.
- Allow at least 38 GiB for the model, plus space for Python, CUDA libraries and temporary files.
- Run the installation commands from the repository root.

```sh
git clone https://github.com/tuyenhm68/basalt-qwen4-local-kit.git
cd basalt-qwen4-local-kit
```

| OS | GPU | Compute capability | Basalt | Automatic download |
|---|---|---|---|---|
| Windows, Ubuntu | RTX 30 | 8.6 | [Ampere v0.7.2-ampere.1](https://github.com/dunkman/Basalt-Ampere/releases/tag/v0.7.2-ampere.1) | [Heretic Q4_K_S-MTP](https://huggingface.co/ristiisa/Qwen4-35B-A3B-Heretic-Q4_K_S-Basalt-Ampere) · 37.7 GB |
| Windows | RTX 40 | 8.9 | [Ada v0.7.3-ada.5](https://github.com/KurrynDev13/Basalt-Ada/releases/tag/v0.7.3-ada.5) | [NVFP4](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) · 34.4 GB |
| Windows, Ubuntu | RTX 50 | 12.0 | [Basalt v0.7.3](https://github.com/jesdga95/basalt/releases/tag/v0.7.3) | [NVFP4](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) · 34.4 GB |

**API key.** The server listens on all network interfaces (`0.0.0.0:8080`) by default. The examples below generate a random key for a fresh installation. Reuse your existing key on reinstall to keep clients connected. Never use the placeholder `CHANGE-ME-BEFORE-LAN-USE` on a LAN.

## Windows

### Double-click to install

1. If you downloaded a ZIP file, extract the entire archive first.
2. Double-click `install.bat` at the repository root. Approve Windows prompts if you trust the installer. Keep the window open while the model downloads.
3. The window closes automatically after a successful install. To start the server, double-click `Start-Qwen4.bat` next to `install.bat`. On failure, the window stays open with the error. After a network interruption, run `install.bat` again to resume the model download.

Basalt installs in the folder containing `install.bat`. Extract the repository to a drive with enough free space and keep this folder after installation. Models are stored in `.\models`. For an existing installation elsewhere, pass `-InstallDir "$HOME\basalt"` when updating or downloading models to keep using that installation. Existing files are not moved automatically.

The installer generates a random API key for new installations and reuses the existing key on reinstall. You can find `MY_API_KEY` in `Start-Qwen4.bat`. Keep this key private.

### Optional PowerShell installation

To specify a key for a fresh installation, open PowerShell at the repository root. This example generates a new key. Replace `([guid]::NewGuid().ToString("N"))` with your own key if needed.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\windows\Install-Basalt-Windows.ps1 -ApiKey ([guid]::NewGuid().ToString("N"))
```

Run this command only if you trust the downloaded code. `-ExecutionPolicy Bypass` applies to the new PowerShell process without changing saved policies. If scripts are still blocked, check `Get-ExecutionPolicy -List` and contact your administrator if Group Policy is enforced.

After checking the GPU and driver, the script installs only missing prerequisites. It downloads [Visual C++ Redistributable x64](https://aka.ms/vc14/vc_redist.x64.exe) from Microsoft and [Miniconda x64](https://repo.anaconda.com/miniconda/Miniconda3-latest-Windows-x86_64.exe) from Anaconda and verifies each digital signature before running the installer. WinGet is optional. Windows may ask for administrator approval for Visual C++. If prompted to restart, reboot Windows and run the installer again.

Miniconda installs for the current user in `$env:USERPROFILE\miniconda3` without replacing the default Python or adding Python directories to `PATH`. The script creates the `basalt` environment with Python 3.12, installs CUDA 13 DLLs, downloads the model and writes the launcher.

For new environments, the installer uses only `conda-forge` to obtain Python 3.12, pip and their dependencies. Your existing Conda channel settings stay unchanged. If an older installer stopped with `CondaToSNonInteractiveError`, update the repository and rerun `install.bat`. Keep your existing Miniconda installation.

The installer checks `CONDA_EXE`, then `PATH` and common Miniconda, Anaconda and Miniforge folders. For a custom location, set `$env:CONDA_EXE` to the executable before running the installer.

A full install runs `conda init --user` for the current user's CMD and PowerShell. Use `-SkipCondaInit` to leave shell settings unchanged. `-CheckOnly` and `-ModelOnly` skip initialization. The launcher and updater use `Find-Conda.ps1` so you do not need to activate the environment manually.

To optionally verify Conda after installation, open a new CMD or PowerShell window and run `conda --version` and `conda env list`. You do not need to repeat `conda init --user` after a reboot.

### Installation options

| Option | Effect |
|---|---|
| `-CheckOnly` | Preview GPU, context, model and missing prerequisites without downloading or installing anything. |
| `-ModelOnly` | Download or resume the model without changing the environment or launcher. |
| `-InstallDir` | Defaults to the repository root. |
| `-SkipModelDownload` | Supply your own `.basalt` file in `.\models`. |
| `-Port 8080` | Set the HTTP port. |
| `-OpenFirewall` | Open the TCP port on Private and Domain networks. Requires administrator rights. |

### Start the server and test chat

Windows launchers enable image input by default with `--vision dynamic`. If your custom model lacks `vision/mmproj`, remove `--vision dynamic` from the launcher.

```powershell
& ".\Start-Qwen4.bat"
```

Leave the server running. In a second PowerShell window, send a test message. Use `--notk` to turn off reasoning.

```powershell
& ".\ask.bat" "Hello"
& ".\ask.bat" --notk "Explain MoE in one sentence"
```

## Ubuntu

### 1. Install with one command

Extract the entire repository and open a terminal at its root as a regular user on Ubuntu 24.04 or newer (x86-64). An NVIDIA R580 or newer driver and Internet access are required.

```bash
bash install.sh
```

The installer uses APT for missing system packages. Ubuntu may prompt for your `sudo` password. You do not need to install Python, pip or the CUDA Toolkit yourself. The script sets up a Python 3.12+ `.venv`, checks Basalt and the CUDA libraries, then downloads the appropriate model. Run the same command again to resume interrupted downloads.

Basalt installs in the folder containing `install.sh`. Extract the repository to a drive with enough space and keep the folder after installation. A random API key is stored in `./.basalt-config` with mode `600`. Reinstalling preserves existing settings and keys, replacing the sample key if present. Use `API_KEY` or `PORT` to override them. Keep this file private.

- Preview only: `bash install.sh --check`.
- Custom folder: `bash install.sh "/mnt/ssd/Basalt"`. Run the installed scripts from that directory.
- Bring your own model: run `SKIP_MODEL_DOWNLOAD=1 bash install.sh` and put the `.basalt` file in `./models/`.

If you already installed in `~/basalt`, run `bash install.sh ~/basalt` to keep using that directory. The default installation does not move existing files.

### 2. Start the server and test chat

```bash
bash ./start_qwen4.sh
```

Open a second terminal to send a prompt.

```bash
bash ./ask.sh "Hello"
bash ./ask.sh --notk "Explain MoE in one sentence"
```

## Resume a download

Both installers make up to five attempts. Keep the `.part` file and run the matching command below from the repository using the original installation path. The file becomes a `.basalt` model only after size and SHA-256 verification. If the `models` folder already contains a nonempty `.basalt` file, the installer skips the download without revalidating that file.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\windows\Install-Basalt-Windows.ps1 -ModelOnly
```

```bash
bash ./download_model.sh
```

<a id="cloudflare"></a>
## Export URL with Cloudflare

Sharing is **off by default**. From the installation folder, double-click `Export-URL.bat` on Windows or run `bash export_url.sh` on Ubuntu. The first run downloads the optional HTTP dependencies and a [checksum-verified cloudflared binary](https://github.com/cloudflare/cloudflared/releases/tag/2026.12.0) into `~/.basalt-share`. You do not need to open a router port.

On Windows, double-click `Export-URL.bat` and choose Quick or Named. If Basalt is offline, the tool runs `Start-Qwen4.bat` in the same console with its usual LAN settings and waits up to five minutes. Press S then Enter to stop the tunnel and the server it launched. An existing server stays running. Check, status and stop never launch Basalt.

On Ubuntu, run `bash export_url.sh` to start Quick Tunnel directly. Outside SSH, the interactive terminal shows the URL and newly generated Internet key together. Press **Enter** to copy the key with `wl-copy` or `xclip`, or select it manually. A preset key stays hidden until you press **K** then Enter. Keep the terminal private. For Named Tunnel use `bash export_url.sh named --start --hostname ai.example.com`. The script reuses an existing server or launches the normal Basalt server (including LAN access) and waits up to five minutes. Press S then Enter to stop sharing. Only a server started by this command is stopped.

Run `bash export_url.sh check` or `Export-URL.bat check` to verify local authentication and the model list without opening a tunnel. If the connection is refused, keep Basalt running in a separate terminal and check its port (default 8080). Set `BASALT_LOCAL_PORT` if needed.

| Menu | Use | Client setting |
|---|---|---|
| 1. [Quick Tunnel](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) | Temporary test URL without a domain or account. The address changes on restart. | Set `"stream": false`. Quick Tunnels do not support SSE. |
| 2. [Named Tunnel](https://developers.cloudflare.com/tunnel/get-started/) | Stable hostname on a domain managed by Cloudflare. Recommended for streaming clients. | Supports `"stream": true` and regular JSON responses. |

### Local Kit Control Panel

Start Export URL in an interactive terminal. After the public route is verified, open the **private Control Panel link** printed there, including everything after `#`. It opens a separate dashboard at `127.0.0.1:18089`. The link grants access to both keys and session controls. Keep it private, avoid terminal logging and reopen the full link after a browser refresh. Never route Cloudflare to this port.

**Windows to Ubuntu over SSH.** From Windows Terminal, forward both loopback ports before starting Export URL on Ubuntu. Replace the host and folder as needed.

```sh
ssh -L 127.0.0.1:18089:127.0.0.1:18089 -L 127.0.0.1:8080:127.0.0.1:8080 tuyenhm@HOST
cd ~/Downloads/basalt-qwen4-local-kit
bash export_url.sh
```

Open the printed link on Windows. The second forward is only for **Open UI**. Replace both occurrences of 8080 with the configured Basalt port. If that port is busy locally, omit the second forward and do not use Open UI. Confirm the destination before pasting an admin key.

- Copy the public URL, model ID and Internet key for a client. Use **Copy admin key** only for the original local Basalt dashboard. The model list refreshes every ten seconds. Tunnel status reflects the verified connector session.
- **Keep this Internet key across restarts** is off by default. Enabling it saves the current Internet key as plain text under `~/.basalt-share/<installation-id>/internet.key` in the server user's profile. Protect that directory. **Rotate Internet key** and terminal **R** also replace the saved key when enabled. Unchecking deletes the saved copy and keeps the current session active. Quick Tunnel URLs still change.
- `BASALT_SHARE_KEY` takes precedence and disables panel key management. Remove it to resume the saved setting. **Stop sharing** closes the panel, tunnel and any server started by Export URL.
- The panel uses the Local Kit gateway and authenticated `/v1/models`. It does not modify Basalt or its update process. The installer matrix above still applies. Ubuntu RTX 40 has no bundled profile. If port 18089 is busy, use the terminal shortcuts.

### Named Tunnel setup

1. In the Cloudflare dashboard, create a **dedicated Cloudflare Tunnel** using the cloudflared connector. Use only a tunnel you control. Its remote configuration determines which local services Cloudflare can reach.
2. Add a **Published application** route, for example `ai.example.com`. Select **HTTP** and enter `127.0.0.1:18088` as the service. Leave the path blank. **Never point it to Basalt port 8080**. That would bypass the gateway and expose the dashboard.
3. Copy only the tunnel token from the connector setup command. The kit starts its own connector. On Windows select option 2, enter the hostname without a scheme or path, then paste the token at the hidden prompt. Keep the token on the host.
4. Wait for **Base URL**. The launcher verifies the public route using an unauthenticated request and a unique response header. Redirects, Cloudflare Access sign-in pages and browser challenges block this check.

### Connect and stop

In both Quick and Named mode, press **Enter** alone to copy the Internet API key. For other shortcuts, type a letter then press Enter. **A** copies the local Admin API key without displaying it. **L** lists the local Basalt UI and possible LAN addresses. Use the admin key only with your own local Basalt UI. **C** copies the public URL. **K** shows the Internet key. **R** rotates only the Internet key. **S** stops sharing. Ubuntu clipboard access requires a graphical session with `wl-copy` or `xclip`. You can also use `Stop-Export.bat` or `bash stop_export.sh` in the same installation.

**SSH from Windows Terminal.** Run `bash export_url.sh clipboard-check` over a direct interactive SSH connection outside tmux or screen. Paste into Notepad and confirm you see `Basalt-clipboard-test`. Then run `bash export_url.sh`. Press **Enter** for the Internet API key, **A** then Enter for the admin key, or **C** then Enter for the URL. These shortcuts send OSC 52 to the client terminal without Ubuntu desktop tools. The Internet key stays hidden on startup over SSH. Use a trusted terminal without session logging. OSC 52 cannot confirm a clipboard write, so test before using real keys.

**Ubuntu Desktop.** The Ubuntu installer tries to install the clipboard tool for the active desktop. For existing installs, run `sudo apt install wl-clipboard xclip` in a second terminal and retry **A**. X11 also supports `xsel`. A plain SSH session without a graphical display cannot access the desktop clipboard. Run `bash export_url.sh clipboard-check` to replace the clipboard with `Basalt-clipboard-test` and diagnose the desktop session without loading the Basalt configuration or starting a tunnel.

Set the OpenAI-compatible client's base URL to the displayed address including `/v1`. Use the **Internet key** as its API key. The local Basalt key and Cloudflare tunnel token must stay private. Use `GET /v1/models` to retrieve the model ID. To use the bundled `ask` scripts remotely, set `ASK_URL` to the full address ending in `/v1/chat/completions` and `ASK_KEY` to the Internet key. Both scripts automatically disable streaming for Quick Tunnel. Set `ASK_STREAM=0` to force JSON elsewhere.

- Direct commands are `Export-URL.bat quick`, `Export-URL.bat named --hostname ai.example.com`, `bash export_url.sh quick` and `bash export_url.sh named --hostname ai.example.com`. Use `status` or `stop` instead of `quick` to inspect or end the session.
- By default each launch generates a random Internet key. For automation, provide `BASALT_SHARE_KEY` (32–128 random letters, digits or `_.~-`), plus `BASALT_SHARE_HOST` and `TUNNEL_TOKEN` for Named. Inject secrets from a secret manager. Rotating in the menu does not change saved environment variables.
- The launcher reads the local port and key from the installation. For custom servers use `BASALT_LOCAL_PORT` and `BASALT_LOCAL_KEY`. The server must reject anonymous requests. One gateway can listen on `127.0.0.1:18088` at a time.
- Only `GET /v1/models` and JSON `POST` requests to `/v1/chat/completions`, `/v1/messages` and `/v1/responses` are forwarded. Use `Authorization: Bearer <internet-key>` or `x-api-key`. Admin pages, logs and other routes are blocked. Use inline base64 images with a vision-capable server. Limit each body to 16 MiB, with up to two simultaneous requests and 60 requests per minute across the gateway.
- Cloudflare terminates HTTPS. Only share with trusted clients. Existing LAN exposure is unchanged. [SSE](https://developers.cloudflare.com/tunnel/troubleshooting/) heartbeats help during long prompts. Long non-streaming requests can still hit [HTTP 524](https://developers.cloudflare.com/support/troubleshooting/http-status-codes/cloudflare-5xx-errors/error-524/).

<a id="update"></a>
## Auto Update

On every start, the Windows and Ubuntu launchers check GitHub Releases for the latest stable x64 build matching the first GPU in `nvidia-smi`. The GitHub request times out after five seconds. If a newer version is available, type **Y** or **Yes** to download, verify and install it before the server starts. **Enter** or **N** keeps the installed version. Offline and noninteractive starts continue without updating. If an approved update fails, review the error before restarting.

To skip the startup check, set `$env:BASALT_CHECK_UPDATES = "0"` in PowerShell before starting the batch file or run `BASALT_CHECK_UPDATES=0 bash ./start_qwen4.sh`. This does not disable manual updates.

Existing installations need the updated launcher and `basalt_update.py`. On Ubuntu, run `bash ubuntu/start_qwen4.sh` from the updated checkout for the default installation. On Windows, back up your launcher and rerun the installer with your existing installation directory, API key and port, then use the generated `Start-Qwen4.bat`. Custom launchers and direct engine invocations do not automatically gain this feature.

**1. Check while the server is running.** Run the command for your OS from the repository root. Existing installations work without reinstalling Basalt.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\windows\Update-Basalt-Windows.ps1 -CheckOnly
```

```bash
bash ./update_basalt_ubuntu.sh --check-only
```

**2. Apply an update.** Stop Basalt with Ctrl+C in its terminal. Run one of the commands below, then restart with your usual launcher and test a prompt. Do not start the server while files are being replaced.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\windows\Update-Basalt-Windows.ps1
```

```bash
bash ./update_basalt_ubuntu.sh
```

**3. Roll back if needed.** Stop Basalt first. These commands restore the last saved installation without contacting GitHub. Use this option after an interrupted file replacement as well.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\windows\Update-Basalt-Windows.ps1 -Rollback
```

```bash
bash ./update_basalt_ubuntu.sh --rollback
```

### What changes

- The updater compares the release tag and SHA-256 metadata. Known current releases skip the archive download. Older untracked builds may need a one-time archive comparison. A missing or incorrect GitHub digest stops the update.
- The updater stages the engine, server, tools, data and documentation, installs Python wheels into the staged tools directory, and checks the version and help output against launcher flags. A failed post-install check triggers automatic restoration. The checks do not run inference.
- Models, API keys, launchers, context settings, Conda and the Ubuntu virtual environment stay in place. Backups under `.basalt-updates/` consume disk space. Only the most recent backup is available through the rollback command. Keep it until you have tested the new version.
- On Linux, use Ubuntu 24.04 x86-64 with the CUDA 13 runtime and cuBLAS installed by this kit. The Ampere v0.7.2-ampere.1 binary needs glibc 2.38 or later. If the loader reports missing libraries, repair the runtime before retrying.
- Use Python 3.12+ and curl. Windows resolves Python from the Conda environment named in the launcher and supports older launchers with a saved Python path. Override with `-CondaEnvName` or `-PythonPath`. Ubuntu prefers the installed `.venv`. Keep `basalt_update.py` at the repository root when running from source. New installations from a complete checkout include a copy of the updater.

## API

Open [Basalt UI](http://localhost:8080/), enter the key and click **Connect**. Paste only the value, without the `Bearer` prefix or variable assignment. Adjust the URL if you changed the port.

| Setting | Default value |
|---|---|
| OpenAI Base URL | `http://localhost:8080/v1` |
| Chat Completions | `POST /v1/chat/completions` |
| Model ID and context | `GET /v1/models` |
| Anthropic Base URL | `http://localhost:8080` |
| Anthropic Messages | `POST /v1/messages` |

- **Windows** — `ask.bat` reads the key and port from `Start-Qwen4.bat` or `run_qwen.bat` in the same directory.
- **Ubuntu** — `ask.sh` and the server share `./.basalt-config`. Restart the server after changing `MY_API_KEY` or `PORT`.
- **LAN** — Replace `localhost` with the server IP. When running `ask` remotely, set `ASK_URL` to the full Chat Completions URL and set `ASK_KEY` in the same terminal. Use a trusted private network because HTTP does not encrypt keys or messages.

For Claude Code in Bash, set `ASK_KEY` first and replace `SERVER_IP` with the actual address.

```bash
export ANTHROPIC_BASE_URL="http://SERVER_IP:8080"
export ANTHROPIC_AUTH_TOKEN="$ASK_KEY"
claude
```

## Default context by VRAM

| VRAM | Windows RTX 30/40 | Windows RTX 50 | Ubuntu RTX 30/50 |
|---|---:|---:|---:|
| 4–6 GB | 8192 | 8192 | 8192 |
| 8–10 GB | 16384 | 32768 | 32768 |
| 12 GB | 32768 | 32768 | 65536 |
| 16–20 GB | 65536 | 65536 | 65536 |
| ≥ 24 GB | 204800 | 204800 | 204800 |

These token counts are starting points for a single GPU. Systems with less than 8 GB of VRAM may fail to load the model. The installer selects `--ple-io direct` below 46 GiB of reported system RAM and `ram` at or above that threshold. When switching GPU architectures, install in a separate folder to avoid reusing an incompatible binary.

<a id="troubleshooting"></a>
## Troubleshooting

| Symptom | What to do |
|---|---|
| `401`, `403` | Compare the client key with `MY_API_KEY` on the intended server. Check whether `ASK_KEY` overrides it. |
| Model missing | Check the `models` folder. If it only contains a `.part` file, resume the download. |
| Out of VRAM | Lower `MAX_CONTEXT` in the generated Windows launcher or run `MAX_CONTEXT=16384 bash ./start_qwen4.sh`. Use an Ampere-compatible pack on RTX 30. |
| `k8v4` streaming error | Remove `--kv-resident` from older launchers. |
| Missing CUDA DLL or Python module | Check the driver, Python version and installed environment. Rerun the installer with the same key to repair dependencies. |
| `Bad substitution` | Run the script with Bash. |
| Garbled Vietnamese text in PowerShell | Use `ask.bat` to send UTF-8 text. |
| Slow model reads | Store the model on an NVMe SSD. If RAM permits, try `PLE_IO=ram`. |

## Tests

The [tests/](tests/) directory covers GPU selection, resumable downloads and checksum verification with simulated data. These tests do not benchmark inference on physical GPUs.
