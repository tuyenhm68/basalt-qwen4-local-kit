# Basalt Qwen4-35B-A3B

[Tiếng Việt](README.vi.md) · **English**

Run Qwen4-35B-A3B locally on an NVIDIA GPU. The installer picks the Basalt build and model for the first GPU listed by `nvidia-smi`, then configures the launcher for its VRAM. Use the web dashboard, chat from a terminal, or connect an API client.

[Windows](#windows) · [Ubuntu](#ubuntu) · [Localhost.run](#localhost-run) · [Auto Update](#update) · [API](#api) · [Troubleshooting](#troubleshooting)

Open **start.bat** on Windows or run **bash start.sh** on Ubuntu. The first run installs Basalt. Open it again to choose an action. Keep the included folders together. Choose **2** only when you want Internet sharing.

| # | Action | Windows (CMD) | Ubuntu |
|---|---|---|---|
| 1 | Start locally | `start.bat start` | `bash start.sh start` |
| 2 | Share online and open Control Panel | `start.bat export` | `bash start.sh export` |
| 3 | Show sharing status | `start.bat status` | `bash start.sh status` |
| 4 | Stop sharing | `start.bat stop` | `bash start.sh stop` |
| 5 | Check API | `start.bat check` | `bash start.sh check` |
| 6 | Check for updates | `start.bat version` | `bash start.sh version` |
| 7 | Update | `start.bat update` | `bash start.sh update` |
| 8 | Install or repair | `start.bat install` | `bash start.sh install` |

Internal scripts live in `kit/`. When upgrading, choose **8** to generate `kit/Start-Qwen4.bat` or `kit/start_qwen4.sh`. Older files in the root are retained. Back up custom settings before reinstalling.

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
2. Double-click `start.bat` at the repository root. Approve Windows prompts if you trust the installer. Keep the window open while the model downloads.
3. Reopen `start.bat` and choose **1** to start locally. If a download was interrupted, choose **8** to resume.

Basalt installs in the folder containing `start.bat`. Extract the repository to a drive with enough free space and keep this folder after installation. Models are stored in `.\models`. For an existing installation elsewhere, pass `-InstallDir "$HOME\basalt"` when updating or downloading models to keep using that installation. Existing files are not moved automatically.

The installer generates a random API key for new installations and reuses the existing key on reinstall. You can find `MY_API_KEY` in `kit/Start-Qwen4.bat`. Keep this key private.

### Optional PowerShell installation

To specify a key for a fresh installation, open PowerShell at the repository root. This example generates a new key. Replace `([guid]::NewGuid().ToString("N"))` with your own key if needed.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\windows\Install-Basalt-Windows.ps1 -ApiKey ([guid]::NewGuid().ToString("N"))
```

Run this command only if you trust the downloaded code. `-ExecutionPolicy Bypass` applies to the new PowerShell process without changing saved policies. If scripts are still blocked, check `Get-ExecutionPolicy -List` and contact your administrator if Group Policy is enforced.

After checking the GPU and driver, the script installs only missing prerequisites. It downloads [Visual C++ Redistributable x64](https://aka.ms/vc14/vc_redist.x64.exe) from Microsoft and [Miniconda x64](https://repo.anaconda.com/miniconda/Miniconda3-latest-Windows-x86_64.exe) from Anaconda and verifies each digital signature before running the installer. WinGet is optional. Windows may ask for administrator approval for Visual C++. If prompted to restart, reboot Windows and run the installer again.

Miniconda installs for the current user in `$env:USERPROFILE\miniconda3` without replacing the default Python or adding Python directories to `PATH`. The script creates the `basalt` environment with Python 3.12, installs CUDA 13 DLLs, downloads the model and writes the launcher.

For new environments, the installer uses only `conda-forge` to obtain Python 3.12, pip and their dependencies. Your existing Conda channel settings stay unchanged. If an older installer stopped with `CondaToSNonInteractiveError`, update the repository and rerun `start.bat`. Keep your existing Miniconda installation.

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
.\start.bat start
```

Leave the server running. In a second PowerShell window, send a test message. Use `--notk` to turn off reasoning.

```powershell
.\start.bat ask "Hello"
.\start.bat ask --notk "Explain MoE in one sentence"
```

## Ubuntu

### 1. Install with one command

Extract the entire repository and open a terminal at its root as a regular user on Ubuntu 24.04 or newer (x86-64). An NVIDIA R580 or newer driver and Internet access are required.

```bash
bash start.sh
```

The installer uses APT for missing system packages. Ubuntu may prompt for your `sudo` password. You do not need to install Python, pip or the CUDA Toolkit yourself. The script sets up a Python 3.12+ `.venv`, checks Basalt and the CUDA libraries, then downloads the appropriate model. Run `bash start.sh install` to resume interrupted downloads.

Basalt installs in the folder containing `start.sh`. Extract the repository to a drive with enough space and keep the folder after installation. A random API key is stored in `./.basalt-config` with mode `600`. Reinstalling preserves existing settings and keys, replacing the sample key if present. Use `API_KEY` or `PORT` to override them. Keep this file private.

- Preview only: `bash start.sh install --check`.
- Custom folder: `bash start.sh install "/mnt/ssd/Basalt"`. Run the installed scripts from that directory.
- Bring your own model: run `SKIP_MODEL_DOWNLOAD=1 bash start.sh install` and put the `.basalt` file in `./models/`.

If you already installed in `~/basalt`, run `bash start.sh install ~/basalt` to keep using that directory. The default installation does not move existing files.

### 2. Start the server and test chat

```bash
bash start.sh start
```

Open a second terminal to send a prompt.

```bash
bash start.sh ask "Hello"
bash start.sh ask --notk "Explain MoE in one sentence"
```

## Resume a download

Both installers make up to five attempts. Keep the `.part` file and run the matching command below from the repository using the original installation path. The file becomes a `.basalt` model only after size and SHA-256 verification. If the `models` folder already contains a nonempty `.basalt` file, the installer skips the download without revalidating that file.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\windows\Install-Basalt-Windows.ps1 -ModelOnly
```

```bash
bash ./download_model.sh
```

<a id="localhost-run"></a>
## Export URL with Localhost.run

To share over the Internet, choose **2** in the menu or run `start.bat export` on Windows or `bash start.sh export` on Ubuntu. The launcher starts Basalt if needed, waits up to five minutes and opens a tunnel. The first run downloads HTTP dependencies to `~/.basalt-share`. Keep the terminal open.

OpenSSH Client and outbound SSH to localhost.run on port 22 are required. If missing, install OpenSSH Client in Windows Optional Features or run `sudo apt install openssh-client` on Ubuntu. No service account or domain is required.

Wait for **Base URL**, then open Control Panel to copy the URL, Internet key and model ID. In DeepSeek Harness select OpenAI Chat Completions and enable SSE streaming. The explicit `localhost` argument remains supported for existing launch commands.

Run `bash start.sh check` or `start.bat check` to verify local authentication and the model list without opening a tunnel. If the connection is refused, keep Basalt running in a separate terminal and check its port (default 8080). Set `BASALT_LOCAL_PORT` if needed.

The [free service](https://localhost.run/docs) requires no account. It can throttle traffic or rotate the domain. Copy the latest verified URL again after a change. Only the API gateway is forwarded. The provider terminates HTTPS and can read prompts, answers and the Internet key. Use a temporary key for testing and avoid sensitive content. The launcher pins the [SSH host key](https://localhost.run/docs/security) and disables personal SSH identities. If the connection fails, check OpenSSH and network access, then restart sharing. Do not disable host verification.

If SSH disconnects (including exit 255), the launcher retries after 2, 5, 10, 20 and 40 seconds. Basalt, the panel and the Internet key stay available during retries. A connection lasting at least 60 seconds resets the retry budget. Use **S** then Enter to cancel. Host key failures stop immediately. After recovery, copy the verified URL again and retry interrupted requests manually. If retries run out, start Export URL again.

### Local Kit Control Panel

Start Export URL in an interactive terminal. After the public route is verified, open the **private Control Panel link** printed there, including everything after `#`. It opens a separate dashboard at `127.0.0.1:8089`. The link grants access to both keys and session controls. Keep it private and avoid terminal logging. The current tab remembers the verified panel session across refreshes if session storage is enabled. For a new tab or after restarting Export URL, press **P** then Enter in the terminal and open the full private link again. Never expose this port publicly.

**After updating**, restart Export URL, change the local Base URL in your client to `http://127.0.0.1:8088/v1` and open the new Control Panel link on port `8089`. Keep custom Basalt ports separate from both ports.

**One Internet key for both URLs.** In Control Panel, click **Copy URL** on the desired row and paste it into the Base URL field in DeepSeek Harness. Keep the same **Internet key** and model ID when switching.

| Panel row | When to use it |
|---|---|
| **Internet URL** | Remote access through Localhost.run. The URL may change. |
| **Local API URL** | Use `http://127.0.0.1:8088/v1` on the Export URL host or over SSH. It remains available during tunnel reconnection while the gateway is running. |

The original Basalt server uses the **Admin key** on port `8080` by default. Stopping Export URL also stops port `8088`.

**Windows to Ubuntu over SSH.** From Windows Terminal, forward the three loopback ports before starting Export URL on Ubuntu. Replace the host and folder as needed.

```sh
ssh -o ExitOnForwardFailure=yes -L 127.0.0.1:8089:127.0.0.1:8089 -L 127.0.0.1:8088:127.0.0.1:8088 -L 127.0.0.1:8080:127.0.0.1:8080 tuyenhm@HOST
cd ~/Downloads/basalt-qwen4-local-kit
bash start.sh export
```

Open the printed link on Windows. The port 8080 forward is only for **Open UI**. Replace both occurrences of 8080 with the configured Basalt port. If that port is busy locally, omit the port 8080 forward and do not use Open UI. Confirm the destination before pasting an admin key. If Windows port 8088 is busy, use `-L 127.0.0.1:8090:127.0.0.1:8088` and enter `http://127.0.0.1:8090/v1` in your client.

- Copy either URL, model ID and Internet key for a client. Use **Copy admin key** for **Direct API URL**, the LAN URLs printed by `[server] network`, and the original Basalt dashboard. The model list refreshes every ten seconds. Tunnel status reflects the verified connector session.
- **Keep this Internet key across restarts** is off by default. Enabling it saves the current Internet key as plain text under `~/.basalt-share/<installation-id>/internet.key` in the server user's profile. Protect that directory. **Rotate Internet key** and terminal **R** also replace the saved key when enabled. Unchecking deletes the saved copy and keeps the current session active. Localhost.run URLs still change.
- `BASALT_SHARE_KEY` takes precedence and disables panel key management. Remove it to resume the saved setting. **Stop sharing** closes the panel, tunnel and any server started by Export URL.
- The panel uses the Local Kit gateway and authenticated `/v1/models`. It does not modify Basalt or its update process. The installer matrix above still applies. Ubuntu RTX 40 has no bundled profile. If port 8089 is busy, use the terminal shortcuts.

### Connect and stop

Press **Enter** alone to copy the Internet API key. For other shortcuts, type a letter then press Enter. **A** copies the local Admin API key without displaying it. **L** lists the local Basalt UI and possible LAN addresses. Use the admin key only with your own local Basalt UI. **C** copies the public URL. **K** shows the Internet key. **R** rotates only the Internet key. **S** stops sharing. Ubuntu clipboard access requires a graphical session with `wl-copy` or `xclip`. You can also use `start.bat stop` or `bash start.sh stop` in the same installation.

**SSH from Windows Terminal.** Run `bash start.sh clipboard-check` over a direct interactive SSH connection outside tmux or screen. Paste into Notepad and confirm you see `Basalt-clipboard-test`. Then run `bash start.sh export`. Press **Enter** for the Internet API key, **A** then Enter for the admin key, or **C** then Enter for the URL. These shortcuts send OSC 52 to the client terminal without Ubuntu desktop tools. The Internet key stays hidden on startup over SSH. Use a trusted terminal without session logging. OSC 52 cannot confirm a clipboard write, so test before using real keys.

**Ubuntu Desktop.** The Ubuntu installer tries to install the clipboard tool for the active desktop. For existing installs, run `sudo apt install wl-clipboard xclip` in a second terminal and retry **A**. X11 also supports `xsel`. A plain SSH session without a graphical display cannot access the desktop clipboard. Run `bash start.sh clipboard-check` to replace the clipboard with `Basalt-clipboard-test` and diagnose the desktop session without loading the Basalt configuration or starting a tunnel.

Set the OpenAI-compatible client's base URL to the displayed address including `/v1`. Use the **Internet key** as its API key. The local Basalt key must stay private. Use `GET /v1/models` to retrieve the model ID. To use the bundled `ask` scripts remotely, set `ASK_URL` to the full address ending in `/v1/chat/completions` and `ASK_KEY` to the Internet key. Set `ASK_STREAM=0` to disable streaming.

- Use `bash start.sh status` or `start.bat status` to see the current URL. Replace `status` with `stop` to end sharing.
- For automation, set `BASALT_SHARE_KEY` via a secret manager (32–128 random letters, digits or `_.~-`).
- The launcher reads the local port and key from the installation. For custom servers use `BASALT_LOCAL_PORT` and `BASALT_LOCAL_KEY`. The server must reject anonymous requests. One gateway can listen on `127.0.0.1:8088` at a time.
- Only `GET /v1/models` and JSON `POST` requests to `/v1/chat/completions`, `/v1/messages` and `/v1/responses` are forwarded. Use `Authorization: Bearer <internet-key>` or `x-api-key`. Admin pages, logs and other routes are blocked. Use inline base64 images with a vision-capable server. Limit each body to 16 MiB, with up to two simultaneous requests and 60 requests per minute across the gateway.

<a id="update"></a>
## Auto Update

On every start, the Windows and Ubuntu launchers check GitHub Releases for the latest stable x64 build matching the first GPU in `nvidia-smi`. The GitHub request times out after five seconds. If a newer version is available, type **Y** or **Yes** to download, verify and install it before the server starts. **Enter** or **N** keeps the installed version. Offline and noninteractive starts continue without updating. If an approved update fails, review the error before restarting.

To skip the startup check, set `$env:BASALT_CHECK_UPDATES = "0"` in PowerShell before starting the batch file or run `BASALT_CHECK_UPDATES=0 bash start.sh start`. This does not disable manual updates.

When upgrading from an older kit, back up your settings and choose **8** in the checkout to refresh the startup scripts. For a custom installation, specify the original install directory again.

**1. Check while the server is running.** Run the command for your OS from the repository root. Existing installations work without reinstalling Basalt.

```powershell
.\start.bat version
```

```bash
bash start.sh version
```

**2. Apply an update.** Stop Basalt with Ctrl+C in its terminal. Run one of the commands below, then restart with your usual launcher and test a prompt. Do not start the server while files are being replaced.

```powershell
.\start.bat update
```

```bash
bash start.sh update
```

**3. Roll back if needed.** Stop Basalt first. These commands restore the last saved installation without contacting GitHub. Use this option after an interrupted file replacement as well.

```powershell
.\start.bat rollback
```

```bash
bash start.sh rollback
```

### What changes

- The updater compares the release tag and SHA-256 metadata. Known current releases skip the archive download. Older untracked builds may need a one-time archive comparison. A missing or incorrect GitHub digest stops the update.
- The updater stages the engine, server, tools, data and documentation, installs Python wheels into the staged tools directory, and checks the version and help output against launcher flags. A failed post-install check triggers automatic restoration. The checks do not run inference.
- Models, API keys, launchers, context settings, Conda and the Ubuntu virtual environment stay in place. Backups under `.basalt-updates/` consume disk space. Only the most recent backup is available through the rollback command. Keep it until you have tested the new version.
- On Linux, use Ubuntu 24.04 x86-64 with the CUDA 13 runtime and cuBLAS installed by this kit. The Ampere v0.7.2-ampere.1 binary needs glibc 2.38 or later. If the loader reports missing libraries, repair the runtime before retrying.
- Use Python 3.12+ and curl. Windows resolves Python from the Conda environment named in the launcher and supports older launchers with a saved Python path. Override with `-CondaEnvName` or `-PythonPath`. Ubuntu prefers the installed `.venv`.

## API

Open [Basalt UI](http://localhost:8080/), enter the key and click **Connect**. Paste only the value, without the `Bearer` prefix or variable assignment. Adjust the URL if you changed the port.

| Setting | Default value |
|---|---|
| OpenAI Base URL | `http://localhost:8080/v1` |
| Chat Completions | `POST /v1/chat/completions` |
| Model ID and context | `GET /v1/models` |
| Anthropic Base URL | `http://localhost:8080` |
| Anthropic Messages | `POST /v1/messages` |

- **Windows** — `start.bat ask` reads the key and port from `kit/Start-Qwen4.bat`.
- **Ubuntu** — `bash start.sh ask` and the server share `./.basalt-config`. Restart the server after changing `MY_API_KEY` or `PORT`.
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
| Out of VRAM | Lower `MAX_CONTEXT` in the generated Windows launcher or run `MAX_CONTEXT=16384 bash start.sh start`. Use an Ampere-compatible pack on RTX 30. |
| `k8v4` streaming error | Remove `--kv-resident` from older launchers. |
| Missing CUDA DLL or Python module | Check the driver, Python version and installed environment. Rerun the installer with the same key to repair dependencies. |
| `Bad substitution` | Run the script with Bash. |
| Garbled Vietnamese text in PowerShell | Use `start.bat ask` to send UTF-8 text. |
| Slow model reads | Store the model on an NVMe SSD. If RAM permits, try `PLE_IO=ram`. |

## Tests

The [tests/](tests/) directory covers GPU selection, resumable downloads and checksum verification with simulated data. These tests do not benchmark inference on physical GPUs.
