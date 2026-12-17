# Basalt Qwen4-35B-A3B

[Tiếng Việt](README.vi.md) · **English**

Run Qwen4-35B-A3B locally on an NVIDIA GPU. The installer picks the Basalt build and model for the first GPU listed by `nvidia-smi`, then configures the launcher for its VRAM.

**Windows** — Double-click `install.bat` once to install. Then open `start.bat` whenever you want to run Basalt.

**Ubuntu** — Install once with `bash install.sh`. Then run `bash start.sh` whenever you want to use Basalt.

Use `http://127.0.0.1:8080/v1` on this machine or `http://LAN_IP:8080/v1` from the LAN. Both use `MY_API_KEY`. The launcher opens no Internet tunnel. Basalt listens on all interfaces, so limit firewall access to trusted networks.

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
3. If the download stops, rerun `install.bat` to resume.
4. After installation, double-click `start.bat` to launch Basalt and the Control Panel. Keep this window open.

Basalt installs in the folder containing `install.bat`. Extract the repository to a drive with enough free space and keep this folder after installation. Models are stored in `.\models`. For an existing installation elsewhere, pass `-InstallDir "$HOME\basalt"` when updating or downloading models to keep using that installation. Existing files are not moved automatically.

The installer generates a random API key for new installations and reuses the existing key on reinstall. You can find `MY_API_KEY` in `kit/Start-Qwen4.bat`. Keep this key private.

### Optional PowerShell installation

To specify a key for a fresh installation, open PowerShell at the repository root. This example generates a new key. Replace `([guid]::NewGuid().ToString("N"))` with your own key if needed.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\windows\Install-Basalt-Windows.ps1 -SkipStrataIntegration -ApiKey ([guid]::NewGuid().ToString("N"))
```

Run this command only if you trust the downloaded code. `-ExecutionPolicy Bypass` applies to the new PowerShell process without changing saved policies. If scripts are still blocked, check `Get-ExecutionPolicy -List` and contact your administrator if Group Policy is enforced.

After checking the GPU and driver, the script installs only missing prerequisites. It downloads [Visual C++ Redistributable x64](https://aka.ms/vc14/vc_redist.x64.exe) from Microsoft and [Miniconda x64](https://repo.anaconda.com/miniconda/Miniconda3-latest-Windows-x86_64.exe) from Anaconda and verifies each digital signature before running the installer. WinGet is optional. Windows may ask for administrator approval for Visual C++. If prompted to restart, reboot Windows and run the installer again.

Miniconda installs for the current user in `$env:USERPROFILE\miniconda3` without replacing the default Python or adding Python directories to `PATH`. The script creates the `basalt` environment with Python 3.12, installs CUDA 13 DLLs, downloads the model and writes the launcher.

For new environments, the installer uses only `conda-forge` to obtain Python 3.12, pip and their dependencies. Your existing Conda channel settings stay unchanged. If an older installer stopped with `CondaToSNonInteractiveError`, update the repository and rerun `install.bat`. Keep your existing Miniconda installation.

The installer checks `CONDA_EXE`, then `PATH` and common Miniconda, Anaconda and Miniforge folders. For a custom location, set `$env:CONDA_EXE` to the executable before running the installer.

A full install runs `conda init --user` for the current user's CMD and PowerShell. Use `-SkipCondaInit` to leave shell settings unchanged. `-CheckOnly` and `-ModelOnly` skip initialization.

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

Windows launchers enable image input by default with `--vision dynamic`. If your custom model lacks `vision/mmproj`, remove `--vision dynamic` from the launcher.

## Ubuntu

### 1. Install with one command

Extract the entire repository and open a terminal at its root as a regular user on Ubuntu 24.04 or newer (x86-64). An NVIDIA R580 or newer driver and Internet access are required.

```bash
bash install.sh
```

The installer uses APT for missing system packages. Ubuntu may prompt for your `sudo` password. You do not need to install Python, pip or the CUDA Toolkit yourself. The script sets up a Python 3.12+ `.venv`, checks Basalt and the CUDA libraries, then downloads the appropriate model. Run `bash install.sh` to resume interrupted downloads.

Basalt installs in the folder containing `start.sh`. Extract the repository to a drive with enough space and keep the folder after installation. A random API key is stored in `./.basalt-config` with mode `600`. Reinstalling preserves existing settings and keys, replacing the sample key if present. Use `API_KEY` or `PORT` to override them. Keep this file private.

For an existing installation in the repository, run `git pull` and then `bash start.sh`. Startup preserves valid keys and regenerates missing, empty or placeholder keys. If a new key is generated, use **Copy key** in the Control Panel to update your clients.

- Preview only: `bash install.sh --check`.
- Custom folder: `bash install.sh "/mnt/ssd/Basalt"`. Run the installed scripts from that directory.
- Bring your own model: run `SKIP_MODEL_DOWNLOAD=1 bash install.sh` and put the `.basalt` file in `./models/`.

If you already installed in `~/basalt`, run `bash install.sh ~/basalt` to keep using that directory. The default installation does not move existing files.

### 2. Start Basalt and the Control Panel

```bash
bash start.sh
```

## Resume a download

Both installers make up to five attempts. Keep the `.part` file and run the matching command below from the repository using the original installation path. The file becomes a `.basalt` model only after size and SHA-256 verification. If the `models` folder already contains a nonempty `.basalt` file, the installer skips the download without revalidating that file.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\windows\Install-Basalt-Windows.ps1 -ModelOnly
```

```bash
bash install.sh
```

## SSH clipboard on Ubuntu

Connect directly from Windows Terminal. Use shortcuts in the terminal running `bash start.sh` or run a command from the same directory in a second SSH session. No port forwarding or additional server is needed.

| Value | Shortcut | Standalone command |
|---|---|---|
| API key | Enter | `bash start.sh key` |
| LAN API URL | C then Enter | `bash start.sh url` |
| First Model ID | M then Enter | `bash start.sh model` |

Wait for Basalt to be ready before copying the Model ID. Standalone commands read the current configuration. If you used environment overrides at startup, use the shortcuts in that session.

OSC 52 sends data to the SSH client's clipboard. Paste to verify since the terminal does not confirm clipboard writes. Use an interactive SSH terminal outside tmux and screen. Avoid session logging because OSC 52 data can be decoded. **K then Enter** displays the key in plain text.

## Local Control Panel

Run `start.bat` or `bash start.sh` and open the **private link** printed next to `Control Panel (rieng tu)`. Include the code after `#`. Anyone with access to this link and the panel can copy the API key. Keep it out of screenshots and shared logs. Refreshing the same tab preserves the session. Use the new link after a restart.

- Use **Copy URL** on the server or **Copy LAN URL** on another device. Selecting a LAN address also updates the **Basalt UI · LAN** link.
- Click **Copy key** for the Basalt API key. Once the models appear, select one and click **Copy ID**.
- Under **Basalt Admin**, click **Open Basalt UI** to sign in automatically in a new tab. Allow pop-ups for the panel if prompted. The tab uses a temporary token. The local proxy adds the Admin key on requests to Basalt. For direct access on port 8080 or over LAN, use **Copy Admin key**, paste it into **API KEY** and click **Connect**.
- The panel listens only on `127.0.0.1:8089`. If the port is busy, Basalt still starts. No Internet tunnel or gateway on port 8088 is needed.

From Windows, connect with `ssh -L 8089:127.0.0.1:8089 user@UBUNTU_IP`, run `bash start.sh` on Ubuntu and open the private link on Windows. Forwarding port 8089 is enough for the panel and **Open Basalt UI**. Use the Ubuntu LAN IP for API clients on Windows.

## API

Open [Basalt UI](http://localhost:8080/), enter the key and click **Connect**. Paste only the value, without the `Bearer` prefix or variable assignment. Adjust the URL if you changed the port.

| Setting | Default value |
|---|---|
| OpenAI Base URL | `http://localhost:8080/v1` |
| Chat Completions | `POST /v1/chat/completions` |
| Model ID and context | `GET /v1/models` |
| Anthropic Base URL | `http://localhost:8080` |
| Anthropic Messages | `POST /v1/messages` |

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
| `401`, `403` | Compare the client key with `MY_API_KEY` on the intended server. |
| Model missing | Check the `models` folder. If it only contains a `.part` file, resume the download. |
| Out of VRAM | Lower `MAX_CONTEXT` in the generated Windows launcher or run `MAX_CONTEXT=16384 bash start.sh`. Use an Ampere-compatible pack on RTX 30. |
| `k8v4` streaming error | Remove `--kv-resident` from older launchers. |
| Missing CUDA DLL or Python module | Check the driver, Python version and installed environment. Rerun the installer with the same key to repair dependencies. |
| `Bad substitution` | Run the script with Bash. |
| Slow model reads | Store the model on an NVMe SSD. If RAM permits, try `PLE_IO=ram`. |

## Tests

The [tests/](tests/) directory covers GPU selection, resumable downloads and checksum verification with simulated data. These tests do not benchmark inference on physical GPUs.
