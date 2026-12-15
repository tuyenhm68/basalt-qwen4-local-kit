# Basalt Qwen4-35B-A3B

[Tiếng Việt](README.vi.md) · **English**

Run Qwen4-35B-A3B locally on an NVIDIA GPU. The installer picks the Basalt build and model for the first GPU listed by `nvidia-smi`, then configures the launcher for its VRAM. Use the web dashboard, chat from a terminal, or connect an API client.

[Windows](#windows) · [Ubuntu](#ubuntu) · [API](#api) · [Strata](#strata) · [Troubleshooting](#troubleshooting)

## Before you install

- Use Windows 10/11 x64 or Ubuntu 24.04 x86-64 with an NVIDIA R580 or newer driver for CUDA 13. Run `nvidia-smi` to check.
- Allow at least 38 GiB for the model, plus space for Python, CUDA libraries and temporary files.
- Run the installation commands from the repository root. Change the example paths if you do not have an `E:` drive or prefer another location.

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

### 1. Prepare PowerShell

If Visual C++ Redistributable and Miniconda are missing, install them with WinGet. Then open Anaconda PowerShell Prompt and return to the repository root.

```powershell
winget install -e --id Microsoft.VCRedist.2015+.x64
winget install -e --id Anaconda.Miniconda3
```

### 2. Check and install

`-CheckOnly` previews the GPU, Basalt build, model and context without installing software. The installer creates a Python 3.12 Conda environment named `basalt`, installs CUDA 13 DLLs, downloads the model and writes the launcher.

```powershell
.\windows\Install-Basalt-Windows.ps1 -CheckOnly
$key = [guid]::NewGuid().ToString("N")
.\windows\Install-Basalt-Windows.ps1 -InstallDir "E:\basalt" -ApiKey $key
```

| Option | Effect |
|---|---|
| `-ModelOnly` | Download or resume the model without changing the environment or launcher. |
| `-SkipModelDownload` | Supply your own `.basalt` file in `E:\basalt\models`. |
| `-Port 8080` | Set the HTTP port. |
| `-OpenFirewall` | Open the TCP port on Private and Domain networks. Requires administrator rights. |
| `-SkipStrataIntegration` | Skip Strata integration and leave existing shortcuts unchanged. |

### 3. Start the server and test chat

```powershell
& "E:\basalt\Start-Qwen4.bat"
```

Leave the server running. In a second PowerShell window, send a test message. Use `--notk` to turn off reasoning.

```powershell
& "E:\basalt\ask.bat" "Hello"
& "E:\basalt\ask.bat" --notk "Explain MoE in one sentence"
```

## Ubuntu

### 1. Prepare and install

The installer reuses a compatible `.venv`, then looks for `python3`, `python` or a versioned Python executable. The server requires Python 3.12 or later. Keep `python-env.sh` alongside the other scripts.

```bash
sudo apt update
sudo apt install -y curl git python3 python3-venv
bash ubuntu/install_basalt_ubuntu.sh --check
API_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(16))')" bash ubuntu/install_basalt_ubuntu.sh ~/basalt
```

To change the port, prefix the install command with `PORT=8081`. To supply your own model, set `SKIP_MODEL_DOWNLOAD=1` and put the file in `~/basalt/models/`.

### 2. Start the server and test chat

```bash
bash ~/basalt/start_qwen4.sh
```

Open a second terminal to send a prompt.

```bash
bash ~/basalt/ask.sh "Hello"
bash ~/basalt/ask.sh --notk "Explain MoE in one sentence"
```

## Resume a download

Both installers make up to five attempts. Keep the `.part` file and run the matching command below from the repository using the original installation path. The file becomes a `.basalt` model only after size and SHA-256 verification. If the `models` folder already contains a nonempty `.basalt` file, the installer skips the download without revalidating that file.

```powershell
.\windows\Install-Basalt-Windows.ps1 -InstallDir "E:\basalt" -ModelOnly
```

```bash
bash ubuntu/download_model.sh ~/basalt
```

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
- **Ubuntu** — `ask.sh` and the server share `~/basalt/.basalt-config`. Restart the server after changing `MY_API_KEY` or `PORT`.
- **LAN** — Replace `localhost` with the server IP. When running `ask` remotely, set `ASK_URL` to the full Chat Completions URL and set `ASK_KEY` in the same terminal. Use a trusted private network because HTTP does not encrypt keys or messages.

For Claude Code in Bash, set `ASK_KEY` first and replace `SERVER_IP` with the actual address.

```bash
export ANTHROPIC_BASE_URL="http://SERVER_IP:8080"
export ANTHROPIC_AUTH_TOKEN="$ASK_KEY"
claude
```

## Strata

The Windows installer looks for Strata Desktop in `%LOCALAPPDATA%\Programs\Strata` and `%ProgramFiles%\Strata`. If found, it backs up the original shortcuts and adds Auto Sync Context to the current user's Desktop and Start Menu. Custom shortcuts are preserved.

1. In Strata, create a custom API connection named `basalt` or `basalt-5050-ubuntu`. Enter the OpenAI base URL and key, then select the exact model ID. The launcher does not create connections.
2. Quit Strata completely, including the system tray. Reopen **Strata** from the Desktop or Start Menu. Running the EXE directly, using an old pinned shortcut or reopening a running instance skips synchronization.
3. The launcher queries connections named `basalt` or beginning with `basalt-`, `basalt_`, `basalt.` or `basalt ` in parallel. The default timeout is four seconds per server. It updates `contextMax` from `/v1/models` by exact model ID. Offline servers, rejected keys, unmatched IDs and missing limits leave the previous value intact.

Use trusted endpoints only. The launcher sends the key to the configured endpoint, does not follow redirects and leaves Strata's compaction thresholds unchanged.

If you installed Strata later or an update replaced the shortcuts, rerun the following command. For a custom path, append `-StrataExe "D:\Apps\Strata\strata-desktop.exe"`.

```powershell
.\windows\Install-StrataLauncher.ps1
```

Preview changes and read the log from the last launch.

```powershell
.\windows\Start-Strata.ps1 -CheckOnly
Get-Content "$env:LOCALAPPDATA\Basalt-Qwen4\StrataLauncher\last-sync.log"
```

To restore the original shortcuts, run `.\windows\Install-StrataLauncher.ps1 -Restore`.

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
| Out of VRAM | Lower `MAX_CONTEXT` in the generated Windows launcher or run `MAX_CONTEXT=16384 bash ~/basalt/start_qwen4.sh`. Use an Ampere-compatible pack on RTX 30. |
| `k8v4` streaming error | Remove `--kv-resident` from older launchers. |
| Missing CUDA DLL or Python module | Check the driver, Python version and installed environment. Rerun the installer with the same key to repair dependencies. |
| `Bad substitution` | Run the script with Bash. |
| Garbled Vietnamese text in PowerShell | Use `ask.bat` to send UTF-8 text. |
| Slow model reads | Store the model on an NVMe SSD. If RAM permits, try `PLE_IO=ram`. |

## Tests

The [tests/](tests/) directory covers GPU selection, resumable downloads, checksum verification and Strata integration with simulated data. These tests do not benchmark inference on physical GPUs.
