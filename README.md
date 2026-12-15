# Basalt Qwen4-35B-A3B One-Click Kit

Bộ công cụ tự động kiểm tra phần cứng, cài đặt môi trường và khởi chạy **Qwen4-35B-A3B** cục bộ tốc độ cao bằng engine **Basalt** (hỗ trợ LAN API Server, Context lên tới 200K–256K, Speculative Decoding `DFlash 2` / `MTP` và Vision).

Hỗ trợ tối ưu sẵn cho 3 cấu hình phần cứng phổ biến:
- **NVIDIA RTX 3090 (24GB VRAM) — Windows 10/11** (`Basalt-Ampere` `sm_86`, Context 200K, ~160–220+ tok/s)
- **NVIDIA RTX 3060 (12GB VRAM) — Windows 10/11** (`Basalt-Ampere` `sm_86`, 3-tier VRAM + RAM streaming, Context 32K–64K)
- **NVIDIA RTX 5050 (8GB VRAM) — Ubuntu 24.04** (`Basalt` Blackwell `sm_120`, hỗ trợ phần cứng FP8/NVFP4, Context 32K)

---

## 1. Cấu trúc thư mục dự án

```text
basalt-qwen4-oneclick/
├── README.md                         # Tài liệu hướng dẫn cài đặt & vận hành chi tiết
├── .gitignore                        # Chặn đẩy nhầm file model (.basalt/.gguf) & DLL lên Git
├── windows/
│   ├── Install-Basalt-Windows.ps1    # Script All-in-One: Kiểm tra phần cứng, tạo Conda, nạp CUDA 13 DLL
│   ├── Start-Qwen4.bat               # Click-đúp khởi động Basalt LAN Server (200K context + API Key)
│   └── ask.bat                       # Công cụ test chat streaming UTF-8 & đo tốc độ tok/s từ CLI
└── ubuntu/
    ├── install_basalt_ubuntu.sh      # Script All-in-One cài đặt cho Ubuntu 24.04 (RTX 5050 / 30-series)
    ├── start_qwen4.sh                # Khởi chạy Basalt LAN Server trên Linux
    └── ask.sh                        # Công cụ test chat streaming & đo TTFT/tok/s trên Linux
```

---

## 2. Phân loại kiến trúc GPU & Bản Model khuyên dùng

| Hệ máy | Kiến trúc CUDA | Bản Binary Basalt | Định dạng Pack `.basalt` tương thích | Cấu hình bộ nhớ khuyến nghị |
| :--- | :--- | :--- | :--- | :--- |
| **RTX 3090 (24GB)** (Windows) | Ampere (`sm_86`) | `Basalt-Ampere` (`v0.7.2-ampere.1+`) | GGUF-converted (`UD-IQ3_XXS`, `UD-Q3_K_XL`, `Q4_K_S`). **Không** dùng gói `hc_fp8` | `--kv k8v4 --kv-resident 20480 --max-context 204800 --ple-io ram` + `BASALT_PLE_CACHED=1` |
| **RTX 3060 (12GB)** (Windows) | Ampere (`sm_86`) | `Basalt-Ampere` (`v0.7.2-ampere.1+`) | GGUF-converted (`UD-IQ3_XXS`, `UD-Q3_K_XL`). **Không** dùng gói `hc_fp8` | `--kv k8v4 --kv-resident 20480 --max-context 32768 --ple-io ram` (RAM >= 48GB) hoặc `direct` |
| **RTX 5050 (8GB)** (Ubuntu 24.04) | Blackwell (`sm_120`) | `Basalt` Upstream (`v0.7.2+`) | Hỗ trợ đầy đủ cả `hc_fp8`, `NVFP4` và GGUF-converted | `--kv k8v4 --kv-resident 20480 --max-context 32768 --ple-io ram` (RAM >= 32GB) |

---

## 3. Chuẩn bị công cụ nền tảng (Dành cho máy mới tinh)

### Trên Windows 10 / 11 (RTX 3090 & RTX 3060)
Mở **PowerShell (Run as Administrator)** và chạy lần lượt các lệnh sau:

```powershell
# 1. Mở khóa chạy script PowerShell nội bộ
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force

# 2. Cài đặt VC++ 2015-2022 Redistributable & Miniconda3 qua winget
winget install -e --id Microsoft.VCRedist.2015+.x64 --accept-package-agreements --accept-source-agreements
winget install -e --id Anaconda.Miniconda3 --accept-package-agreements --accept-source-agreements
```
* Đảm bảo đã cài đặt **NVIDIA Game Ready / Studio Driver >= 570.x** (hỗ trợ CUDA 13). Kiểm tra bằng lệnh `nvidia-smi`.
* Sau khi cài Miniconda, mở cửa sổ **Anaconda PowerShell Prompt** và chạy `conda init powershell`, rồi khởi động lại PowerShell.

### Trên Ubuntu 24.04 LTS (RTX 5050)
```bash
sudo apt update && sudo apt install -y curl wget unzip git python3 python3-venv
# Kiểm tra NVIDIA Driver (>= 580 cho CUDA 13 trên Ubuntu)
nvidia-smi
```

---

## 4. Cài đặt & Sử dụng nhanh (One-Click)

### A. Trên Windows (RTX 3090 / RTX 3060)

**Bước 1: Chạy trình cài đặt tự động**
Copy thư mục `windows` (hoặc giải nén vào `E:\basalt`), mở PowerShell và chạy:
```powershell
cd E:\basalt
.\Install-Basalt-Windows.ps1 -InstallDir "E:\basalt"
```
Script sẽ tự động:
1. Kiểm tra GPU, VRAM, RAM hệ thống và dung lượng ổ cứng trống.
2. Tạo môi trường Conda `basalt` với **Python 3.12**.
3. Cài đặt đầy đủ thư viện (`regex`, `tokenizers`, `jinja2`, `pillow`, `numpy`, `safetensors`, `tiktoken`, `pyyaml`, `requests`).
4. Tự động tải gói wheel CUDA 13 (`nvidia-cublas-cu13`, `nvidia-cuda-runtime-cu13`) và trích xuất các file `cublas64_13.dll`, `cublasLt64_13.dll`, `cudart64_13.dll` đặt thẳng vào `E:\basalt\bin\` (không cần cài bộ CUDA Toolkit nặng hàng chục GB).
5. Tải binary `Basalt-Ampere` (nếu chưa có) và cấu hình thông số tối ưu theo đúng mã GPU của máy.

**Bước 2: Đặt file model `.basalt`**
Đặt file model (ví dụ `Qwen4-35B-A3B-Heretic-Q4_K_S-MTP.basalt` hoặc bản `UD-IQ3_XXS.basalt`) vào thư mục `E:\basalt\models\`.

**Bước 3: Khởi động Server & Test**
- Click đúp **`Start-Qwen4.bat`** để mở Server ở cổng `8080` (tích hợp sẵn Web UI tại `http://localhost:8080`).
- Test từ dòng lệnh bằng **`ask.bat`**:
  ```powershell
  .\ask.bat "Viết đoạn HTML dùng Three.js quay một khối lập phương 3D"
  .\ask.bat --notk "Viết hàm Python kiểm tra số nguyên tố"   # Tắt suy luận (Thinking off)
  ```

---

### B. Trên Ubuntu 24.04 (RTX 5050)

Bộ cài dùng lại `.venv` tương thích hoặc ưu tiên `python3` từ 3.12 trở lên, kể cả 3.14. Nếu thiếu hỗ trợ tạo môi trường ảo, bộ cài dùng gói `python3-venv` của Ubuntu. Giữ file `python-env.sh` cùng thư mục với các script.

```bash
cd ubuntu
chmod +x install_basalt_ubuntu.sh start_qwen4.sh ask.sh
./install_basalt_ubuntu.sh ~/basalt
cd ~/basalt
```
Bộ cài tự tải [NVFP4 cho RTX 5050](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) (34,4 GB) hoặc [Heretic Q4_K_S-MTP cho RTX 3060/3090](https://huggingface.co/ristiisa/Qwen4-35B-A3B-Heretic-Q4_K_S-Basalt-Ampere) (37,7 GB). Nếu thư mục models đã có file `.basalt` khác rỗng, bộ cài giữ nguyên và bỏ qua tải. Để tự chọn model, dùng `SKIP_MODEL_DOWNLOAD=1 bash install_basalt_ubuntu.sh ~/basalt`.

Nếu đã cài hoặc mạng bị ngắt, chạy lệnh sau từ thư mục `ubuntu` của repo đã cập nhật. File `.part` được tải tiếp và chỉ đổi thành `.basalt` sau khi kiểm tra SHA-256.

```bash
bash download_model.sh ~/basalt
```

Khởi động server
```bash
bash "$HOME/basalt/start_qwen4.sh"
```
Test nhanh từ một cửa sổ terminal khác:
```bash
~/basalt/ask.sh "Giải thích ngắn gọn kiến trúc MoE của Qwen4"
~/basalt/ask.sh --notk "Viết hàm Python sắp xếp nhanh Quicksort"
```

---

## 5. Kết nối qua mạng LAN (Claude Code, OpenWebUI, n8n, LiteLLM, MCP)

Khi bật `--host 0.0.0.0`, Basalt bắt buộc sử dụng `--api-key` để bảo vệ kết nối mạng nội bộ. Mặc định trong `Start-Qwen4.bat` và `start_qwen4.sh` đã cấu hình sẵn `MY_API_KEY=CHANGE-ME-BEFORE-LAN-USE` (hãy đổi thành key riêng của bạn).

Khi gọi máy cục bộ, `ask.bat` đọc khóa và cổng từ `Start-Qwen4.bat` hoặc `run_qwen.bat` cùng thư mục. Trên Ubuntu, sửa `MY_API_KEY` trong `~/basalt/.basalt-config` rồi khởi động lại server. Nếu chỉ đặt khóa trong terminal chạy server, hãy đặt `ASK_KEY` trong terminal chạy client. Khi dùng `ASK_URL` trỏ sang máy khác, hãy đặt `ASK_KEY` cho máy đó.

### Mở cổng 8080 trên Windows Firewall (chạy 1 lần với quyền Admin)
```powershell
New-NetFirewallRule -DisplayName "Basalt LLM Server (8080)" `
  -Direction Inbound -Protocol TCP -LocalPort 8080 -Action Allow -Profile Private,Domain
```

### Cấu hình trên ứng dụng Client trong LAN
- **Chuẩn OpenAI API (OpenWebUI, n8n, LiteLLM, Windsurf, OpenClaw):**
  - **Base URL:** `http://<IP_LAN_SERVER>:8080/v1`
  - **API Key:** `CHANGE-ME-BEFORE-LAN-USE`
- **Chuẩn Anthropic Messages API (Claude Code):**
  ```bash
  export ANTHROPIC_BASE_URL="http://<IP_LAN_SERVER>:8080"
  export ANTHROPIC_AUTH_TOKEN="CHANGE-ME-BEFORE-LAN-USE"
  claude
  ```

---

## 6. Bảng xử lý sự cố thường gặp (Troubleshooting)

| Triệu chứng / Thông báo lỗi | Nguyên nhân gốc | Cách khắc phục |
| :--- | :--- | :--- |
| Thiếu `cublas64_13.dll` hoặc `cudart64_13.dll` khi chạy `basalt.exe` | Máy chưa có CUDA 13 Runtime DLLs cạnh file thực thi | Chạy `Install-Basalt-Windows.ps1` (tự động trích DLL từ pip wheel `nvidia-cublas-cu13` vào thư mục `bin\`) |
| `[server] error: Python 3.12 or newer is required` | Môi trường `(base)` của Conda đang dùng Python 3.10/3.11 | Kích hoạt đúng môi trường Python 3.12: `conda activate basalt` |
| `ModuleNotFoundError: No module named 'regex'` (ngắt kết nối ở câu hỏi đầu tiên) | Môi trường Python 3.12 mới tạo thiếu thư viện tokenizer/template | Chạy `pip install regex tokenizers jinja2 pillow numpy safetensors tiktoken pyyaml requests` |
| Tốc độ trên RTX 3090 tụt xuống **~14 tok/s** (thay vì 150–220 tok/s) | Lỗi nghẽn IOPS `FILE_FLAG_NO_BUFFERING` trên Windows khi dùng `--ple-io direct` hoặc ổ cứng chậm | Đặt biến môi trường `set BASALT_PLE_CACHED=1` và chuyển sang `--ple-io ram` (nếu RAM >= 48GB) hoặc đặt model trên SSD NVMe |
| Lỗi `'utf-8' codec can't decode byte 0xf9` khi gọi từ Windows PowerShell 5.1 | `Invoke-RestMethod` của PS 5.1 gửi chuỗi tiếng Việt theo ANSI thay vì UTF-8 | Sử dụng công cụ `ask.bat` đi kèm trong repo (đã ép mảng byte UTF-8 và chạy streaming) |
| Server load model thành công nhưng crash ngay khi gửi tin nhắn đầu tiên trên RTX 3090/3060 | Dùng nhầm bản pack `.basalt` nén `hc_fp8` (chỉ dành cho RTX 40/50-series) hoặc tràn VRAM | Trên dòng RTX 30-series (`sm_86`), chỉ dùng pack chuyển từ GGUF (`UD-IQ3_XXS`, `UD-Q3_K_XL`, `Q4_K_S`); nếu tràn VRAM ở 200K context hãy bỏ cờ `--kv-resident` hoặc tắt bớt ứng dụng ăn VRAM nền |
