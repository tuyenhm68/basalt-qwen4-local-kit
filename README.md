# Basalt Qwen4-35B-A3B

[Tiếng Việt](README.vi.md) · **English**

Run Qwen4-35B-A3B locally on an NVIDIA GPU. The installer picks the Basalt build and model for the first GPU listed by `nvidia-smi`, then configures the launcher for its VRAM.

| Platform | Install once | Start the server | Test in a second terminal |
|---|---|---|---|
| Windows | Double-click `install.bat` | Double-click `start.bat` | `windows\ask.bat "Hello"` (CMD) |
| Ubuntu | `bash install.sh` | `bash start.sh` | `bash ubuntu/ask.sh "Hello"` |

Run these commands from the repository root. Keep the server terminal open. Once the model loads, open the private **Control Panel** link printed there to copy the URL, key and Model ID. Press `Ctrl+C` to stop.

Use `http://127.0.0.1:8080/v1` on this machine or `http://LAN_IP:8080/v1` from the LAN. Both use `MY_API_KEY`. The launcher opens no Internet tunnel. Basalt listens on all interfaces, so limit firewall access to trusted networks.

## Before you install

- Use Windows 10/11 x64 or Ubuntu 24.04 x86-64 with an NVIDIA R580 or newer driver for CUDA 13. Run `nvidia-smi` to check.
- Allow at least 38 GiB for the model, plus space for Python, CUDA libraries and temporary files.

Clone the repository or extract the full ZIP archive. By default, Basalt installs in this folder and stores the model in `models/`. Keep the folder after setup.

```sh
git clone https://github.com/tuyenhm68/basalt-qwen4-local-kit.git
cd basalt-qwen4-local-kit
```

| OS | GPU | Compute capability | Basalt | Automatic download |
|---|---|---|---|---|
| Windows, Ubuntu | RTX 30 | 8.6 | [Ampere v0.7.2-ampere.1](https://github.com/dunkman/Basalt-Ampere/releases/tag/v0.7.2-ampere.1) | [Heretic Q4_K_S-MTP](https://huggingface.co/ristiisa/Qwen4-35B-A3B-Heretic-Q4_K_S-Basalt-Ampere) · 37.7 GB |
| Windows, Ubuntu | RTX 40 | 8.9 | [Ada v0.7.3-ada.5](https://github.com/KurrynDev13/Basalt-Ada/releases/tag/v0.7.3-ada.5) | [NVFP4](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) · 34.4 GB |
| Windows, Ubuntu | RTX 50 | 12.0 | [Basalt v0.7.3](https://github.com/jesdga95/basalt/releases/tag/v0.7.3) | [NVFP4](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) · 34.4 GB |

## Windows

`install.bat` installs missing Visual C++ Redistributable and Miniconda components, prepares the `basalt` Conda environment with Python 3.12 and downloads the model. Accept the Windows elevation prompt for Visual C++ if needed. If Windows requires a reboot, rerun the installer afterwards. You can run `start.bat` without activating Conda.

The installer generates a random API key for new installations and reuses the existing key on reinstall. You can find `MY_API_KEY` in `kit/Start-Qwen4.bat`. Keep this key private.

Optional flags work in CMD, for example `install.bat -CheckOnly`. Use `-SkipCondaInit` to skip shell initialization.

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

Run `bash install.sh` as a regular user. The installer uses APT for missing packages and may ask for your `sudo` password. It sets up Python 3.12+ in `.venv/`, checks the CUDA libraries and downloads the model. Then run `bash start.sh`.

The installer stores the API key and settings in `.basalt-config` with permissions `600`. Keep this file private. Set `API_KEY` or `PORT` during installation to override saved settings.

- Preview only: `bash install.sh --check`.
- Custom folder: `bash install.sh "/mnt/ssd/Basalt"`. Run the installed scripts from that directory.
- Bring your own model: run `SKIP_MODEL_DOWNLOAD=1 bash install.sh` and put the `.basalt` file in `./models/`.

If you already installed in `~/basalt`, run `bash install.sh ~/basalt` to keep using that directory. The default installation does not move existing files.

## Resume a download

Both installers make up to five attempts. Keep the `.part` file and run the matching command below from the repository using the original installation path. The file becomes a `.basalt` model only after size and SHA-256 verification. If the `models` folder already contains a nonempty `.basalt` file, the installer skips the download without revalidating that file.

Windows (CMD) — `install.bat -ModelOnly`. Ubuntu — `bash install.sh`. If you installed elsewhere, use the same destination again.

## Local Control Panel

Run `start.bat` or `bash start.sh` and open the **private link** printed next to `Control Panel (rieng tu)`. Include the code after `#`. Anyone with access to this link and the panel can copy the API key. Keep it out of screenshots and shared logs. Refreshing the same tab preserves the session. Use the new link after a restart.

- Use **Copy URL** on the server or **Copy LAN URL** on another device. Selecting a LAN address also updates the **Basalt UI · LAN** link.
- Click **Copy key** for the Basalt API key. Once the models appear, select one and click **Copy ID**.
- Under **Basalt Admin**, click **Open Basalt UI** to sign in automatically in a new tab. Allow pop-ups for the panel if prompted. The tab uses a temporary token. The local proxy adds the Admin key on requests to Basalt. For direct access on port 8080 or over LAN, use **Copy Admin key**, paste it into **API KEY** and click **Connect**.
- The panel listens only on `127.0.0.1:8089`. If the port is busy, Basalt still starts.

From Windows, connect with `ssh -L 8089:127.0.0.1:8089 user@UBUNTU_IP`, run `bash start.sh` on Ubuntu and open the private link on Windows. Forwarding port 8089 is enough for the panel and **Open Basalt UI**. Use the Ubuntu LAN IP for API clients on Windows.

## API

Open [Basalt UI](http://localhost:8080/), enter the key and click **Connect**. Paste only the value, without the `Bearer` prefix or variable assignment. Adjust the URL if you changed the port.

| Setting | Default value |
|---|---|
| OpenAI Base URL | `http://localhost:8080/v1` |
| Chat Completions | `POST /v1/chat/completions` |
| Available models | `GET /v1/models` |
| Anthropic Base URL | `http://localhost:8080` |
| Anthropic Messages | `POST /v1/messages` |

The `ask` scripts read local settings automatically. To use a remote server, set `ASK_URL` to the full chat endpoint ending in `/v1/chat/completions` and `ASK_KEY` to that server’s key.

## SSH clipboard on Ubuntu

Connect directly from Windows Terminal. Use shortcuts in the terminal running `bash start.sh` or run a command from the same directory in a second SSH session. No port forwarding or additional server is needed.

| Value | Shortcut | Standalone command |
|---|---|---|
| API key | Enter | `bash start.sh key` |
| LAN API URL | C then Enter | `bash start.sh url` |
| First Model ID | M then Enter | `bash start.sh model` |

Wait for Basalt to be ready before copying the Model ID. Standalone commands read the current configuration. If you used environment overrides at startup, use the shortcuts in that session.

OSC 52 sends data to the SSH client's clipboard. Paste to verify since the terminal does not confirm clipboard writes. Use an interactive SSH terminal outside tmux and screen. Avoid session logging because OSC 52 data can be decoded. **K then Enter** displays the key in plain text.

## Default context by VRAM

| VRAM (MiB) | Windows & Ubuntu · RTX 30/40/50 |
|---|---:|
| < 7500 | 8192 |
| 7500–10999 | 32768 |
| 11000–21999 | 65536 |
| ≥ 22000 | 204800 |

These token counts are starting points for a single GPU. Systems with less than 8 GB of VRAM may fail to load the model. The installer selects `--ple-io direct` below 46 GiB of reported system RAM and `ram` at or above that threshold. When switching GPU architectures, install in a separate folder to avoid reusing an incompatible binary.

Set the client’s context window to the running server’s `ctx=` value. The prompt, history, tools and reply share this limit. If the prompt alone exceeds it, compact the conversation or start a new one.

### Automatic reasoning budget and output limits

On Windows and Ubuntu, the kit checks the installed server's `--help` and enables each supported option at startup, including with Auto Tune or after `reset`. No extra arguments are needed. The console shows **Reasoning Budget** and **Fit Max Tokens**. An unavailable option is omitted.

The default `--reasoning-budget-tokens` is `min(context // 8, 8192)`, using the actual context for this launch. For example, 8K, 16K and 32K give 1,024, 2,048 and 4,096 reasoning tokens. At 64K and above (including 200K and 512K), the budget is 8,192.

Keep the client's `max_tokens` above the reasoning budget to leave room for the answer. For example, try 16,384 output tokens with an 8,192 reasoning budget if the remaining context permits. A request's explicit `reasoning_budget_tokens` overrides the server default.

`--fit-max-tokens` reduces the requested output limit when the prompt leaves less room. It cannot summarize history or fit a prompt that already fills the context window. Compact the conversation in the client or start a new one in that case.

### Choose a context window at startup on Windows and Ubuntu

The command-line argument takes priority over `MAX_CONTEXT`, followed by the saved setting. Enter a whole token count from 8192 to 1048576 or use K and M suffixes (1K = 1024, 1M = 1048576). For example, `512K` means `524288`. These commands leave the saved configuration unchanged.

| Shell | One launch | Environment variable | Clear the session variable |
|---|---|---|---|
| CMD | `start.bat 512K` | `set MAX_CONTEXT=524288` then `start.bat` | `set MAX_CONTEXT=` |
| PowerShell | `.\start.bat 512K` | `$env:MAX_CONTEXT='512K'` then `.\start.bat` | `Remove-Item Env:MAX_CONTEXT` |
| Ubuntu | `bash start.sh 512K` | `MAX_CONTEXT=524288 bash start.sh` | Applies to that command only. If exported, run `unset MAX_CONTEXT`. |

**Already installed in the cloned repo?** Stop Basalt and run these commands in PowerShell from the repo root. You can skip reinstalling.

```powershell
git pull
.\start.bat 512K
```

On the first launch, Windows backs up the active legacy launcher as `*.bat.<id>.bak` beside the original and makes its fixed `MAX_CONTEXT` value a fallback. The saved default, key, port and Conda settings stay intact. Keep the backup private because it may contain the API key. If you installed outside the repo, rerun the installer with the original destination to refresh that copy.

On Ubuntu, run `bash start.sh 512K` after pulling in the installation folder. On either system, clear the environment variable and start without arguments to use the saved setting.

### Test context limits on NVIDIA GPUs

Run `nvidia-smi` to check total VRAM. Use the current `ctx=` in the server log to choose the next step, even if it differs from the installer default. The same procedure applies to all supported NVIDIA GPUs.

- At 32K, try 48K, then 64K.
- At 64K, try 96K, then 128K.
- At 128K, try 160K, then 200K. If already at 200K, test stability there first.

Stop the server with **Ctrl+C** before each test. Run **one command** from the installation directory and check stability before moving up.

| Context | Windows (PowerShell) | Ubuntu |
|---|---|---|
| 8K | `.\start.bat 8K` | `bash start.sh 8K` |
| 16K | `.\start.bat 16K` | `bash start.sh 16K` |
| 32K | `.\start.bat 32K` | `bash start.sh 32K` |
| 48K | `.\start.bat 48K` | `bash start.sh 48K` |
| 64K | `.\start.bat 64K` | `bash start.sh 64K` |
| 96K | `.\start.bat 96K` | `bash start.sh 96K` |
| 128K | `.\start.bat 128K` | `bash start.sh 128K` |
| 160K | `.\start.bat 160K` | `bash start.sh 160K` |
| 200K | `.\start.bat 200K` | `bash start.sh 200K` |
| 256K | `.\start.bat 256K` | `bash start.sh 256K` |
| 512K | `.\start.bat 512K` | `bash start.sh 512K` |
| 768K | `.\start.bat 768K` | `bash start.sh 768K` |
| 1M | `.\start.bat 1M` | `bash start.sh 1M` |

**Testing beyond 200K.** The [Qwen4-35B-A3B NVFP4 model card](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) lists a maximum of 1,048,576 tokens. Check that your model and engine version support the target window. Once 200K is stable, try 256K, 512K, 768K and 1M in order. Repeat the checks below at each step. Even with 32 GB of VRAM and 128 GB of RAM, a full 1M request may exceed available memory. These tests leave the installer defaults unchanged.

1. Check that `ctx=` in the server log matches the requested value. Wait for the model to load, then set the same limit in your client.
2. On Windows, run `nvidia-smi -l 2` in another window and monitor RAM in Task Manager. On Ubuntu, run the following in a second terminal while sending requests.

   ```bash
   watch -n 2 'nvidia-smi --query-gpu=name,memory.used,memory.free,utilization.gpu --format=csv; free -h'
   ```

3. Replay the same conversation at each setting, then test longer inputs close to the limit, leaving room for the reply. For example, a 46,684-token prompt leaves only 2,468 tokens at 48K. Use 64K to test a 4,096-token reply.
4. Compare sustained generation speed (`tg`) across several runs with similar cache conditions. A brief speed peak or a successful startup alone cannot establish stability. If you see out-of-memory errors, heavy swapping or a sharp slowdown, return to the last stable setting.

## Automatic tuning on Windows and Ubuntu

After installation, just run `start.bat` on Windows or `bash start.sh` on Ubuntu. For an existing installation in the cloned repo, stop Basalt and run `git pull` first. No confirmation or separate tuning command is required.

1. The launcher uses the saved KV and drafter in `.basalt-performance.json` if they match the GPU, model and engine.
2. Otherwise it searches `benchmarks/` from newest to oldest for a compatible JSON report. Partial reports are usable. Only successful profiles with a positive median generation speed (TG) compete. Older reports lack engine metadata, so the kit checks GPU name, model filename and whether the report predates the engine or model file.
3. With no usable result, the kit benchmarks automatically, saves the fastest measured combination and starts Basalt with the Control Panel. The first launch can take several minutes. Later starts reuse the result, even when you change context.

If the test yields no valid timings, the launcher uses its defaults. If a temporary server cannot be stopped, startup halts to avoid loading a second model. The kit leaves your context, API key and port unchanged.

### Rerun or disable tuning

Stop Basalt first, close other GPU workloads and run **one** command from the installation folder. The test can take several minutes and loads the model separately for each profile.

| CMD | PowerShell | Ubuntu |
|---|---|---|
| `start.bat benchmark` | `.\start.bat benchmark` | `bash start.sh benchmark` |

The benchmark uses the saved context or `MAX_CONTEXT`. For example, run `MAX_CONTEXT=128K bash start.sh benchmark` on Ubuntu. On Windows, set the environment variable as shown above before running the command. If several packs are present, check the printed filename. The benchmark takes the first in alphabetical order.

It compares **k8v4 and int8** with **auto, mtp, dflash2 and dmtp**. Auto leaves the choice to the engine and may duplicate another profile. Each temporary server listens on loopback with a random port and key. It runs one request at a time with the same PLE setting, one warm-up and three measured prompts (explanation, code, JSON). Each measured reply is limited to 192 tokens.

The console shows the current step, elapsed time, progress and estimated time remaining. A warm-up HTTP 503 gets one retry. Failed profiles are skipped. If the temporary server cannot be stopped, the benchmark saves a partial report and stops before loading another model. Press Ctrl+C to cancel.

An explicit `benchmark` always measures again, saves the winner automatically and exits. Start normally to serve requests. Look for `Benchmark settings` in the console.

Use `start.bat reset` or `bash start.sh reset` to clear the saved choice and keep launcher defaults. This disables automatic tuning and report reuse until a manual benchmark succeeds. Reports are preserved.

| Column | Meaning |
|---|---|
| PP / TG | Median prompt processing and generation speeds in tokens/s, as reported by Basalt |
| ACC | Median percentage of offered draft tokens accepted |
| E2E | Median output tokens/s including prompt processing and local API overhead |
| VRAM / RAM | Highest sampled usage in MiB on GPU 0 and across the system, including other programs |

The fastest profile is ranked by median **TG** among completed profiles with timing data. A dash indicates unavailable data. Compare results on the same machine with the same model and context. Short prompts do not test full context capacity, answer quality or concurrent throughput.

The kit saves per-request metrics and errors after each profile in `benchmarks/benchmark-YYYYMMDD-HHMMSS.json`. For installations inside the cloned repo, `git pull` installs the benchmark scripts. For a separate destination, refresh the installed files with the installer.

## Updating the kit

**Windows engine updates.** From the installation folder, run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Update-Basalt-Windows.ps1 -CheckOnly`. To install an update, stop Basalt and repeat the command without `-CheckOnly`. If an older launcher reports a missing `..\basalt_update.py`, pull the latest kit and rerun `install.bat` for the same installation folder. The installer backs up the old launcher before replacing it. In a cloned repo, you can also use `.\windows\Update-Basalt-Windows.ps1` directly.

Stop the server and run `git pull` in the cloned repository. This updates the kit scripts. To refresh the generated launchers, back up custom settings and rerun the installer with the original destination and port.

On Ubuntu, run `bash ubuntu/update_basalt_ubuntu.sh --check-only` from the repo to check the engine version. Stop Basalt and run `bash ubuntu/update_basalt_ubuntu.sh` to update. For a custom install, put the installation path immediately after the script name. The updater selects Basalt-Ada for RTX 40.

**Ubuntu** — Startup preserves valid keys and regenerates missing, empty or placeholder keys. If a new key is generated, use **Copy key** in the Control Panel to update your clients.

## Troubleshooting

| Symptom | What to do |
|---|---|
| `401`, `403` | Compare the client key with `MY_API_KEY` on the intended server. |
| Model missing | Check the `models` folder. If it only contains a `.part` file, resume the download. |
| Out of VRAM | Try `.\start.bat 16K` or `bash start.sh 16K`. Use an Ampere-compatible pack on RTX 30. |
| `k8v4` streaming error | Remove `--kv-resident` from older launchers. |
| Missing CUDA DLL or Python module | Check the driver, Python version and installed environment. Rerun the installer with the same key to repair dependencies. |
| `Bad substitution` | Run the script with Bash. |
| Slow model reads | Store the model on an NVMe SSD. If RAM permits, try `PLE_IO=ram`. |
