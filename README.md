# Basalt Qwen4-35B-A3B One-Click Kit

Bộ cài Qwen4-35B-A3B cho Windows x64 (GeForce RTX 30, 40, 50) và Ubuntu x86-64 (RTX 50). Chọn bản Basalt theo compute capability của GPU đầu tiên trong `nvidia-smi`. Kiểm tra trước khi cài nếu máy có nhiều GPU hoặc đang dùng binary từ máy khác.

---

## 1. Cấu trúc thư mục dự án

```text
basalt-qwen4-oneclick/
├── README.md                         # Tài liệu hướng dẫn cài đặt & vận hành chi tiết
├── .gitignore                        # Chặn đẩy nhầm file model (.basalt/.gguf) & DLL lên Git
├── windows/
│   ├── Install-Basalt-Windows.ps1    # Script All-in-One: Kiểm tra phần cứng, tạo Conda, nạp CUDA 13 DLL
│   ├── Start-Qwen4.bat               # Click-đúp khởi động Basalt LAN Server (bản mẫu 16K, bộ cài tạo launcher riêng)
│   └── ask.bat                       # Công cụ test chat streaming UTF-8 & đo tốc độ tok/s từ CLI
└── ubuntu/
    ├── download_model.sh             # Tải tiếp và kiểm tra SHA-256
    ├── python-env.sh                 # Chọn Python
    ├── install_basalt_ubuntu.sh      # Script All-in-One cài đặt cho Ubuntu 24.04 (RTX 50 / 30-series)
    ├── start_qwen4.sh                # Khởi chạy Basalt LAN Server trên Linux
    └── ask.sh                        # Công cụ test chat streaming & đo TTFT/tok/s trên Linux
```

---

## 2. Phân loại kiến trúc GPU & Bản Model khuyên dùng

| Nền tảng | Compute | Gói Windows/Linux | Model đề xuất |
|---|---|---|---|
| Windows RTX 30 | 8.6 | [Ampere v0.7.2-ampere.1](https://github.com/dunkman/Basalt-Ampere/releases/tag/v0.7.2-ampere.1) | [Q4_K_S-MTP](https://huggingface.co/ristiisa/Qwen4-35B-A3B-Heretic-Q4_K_S-Basalt-Ampere) hoặc pack IQ3 tương thích Ampere |
| Windows RTX 40 | 8.9 | [Ada v0.7.3-ada.5](https://github.com/KurrynDev13/Basalt-Ada/releases/tag/v0.7.3-ada.5) | [NVFP4](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) |
| Windows và Ubuntu RTX 50 | 12.0 | [Basalt v0.7.3](https://github.com/jesdga95/basalt/releases/tag/v0.7.3) | [NVFP4](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) |

### Context mặc định theo VRAM

| VRAM gần đúng | Windows RTX 30/40 | Windows RTX 50 | Ubuntu RTX 50 |
|---|---:|---:|---:|
| 4–6 GB | 8192 | 8192 | 8192 |
| 8–10 GB | 16384 | 32768 | 32768 |
| 12 GB | 32768 | 32768 | 65536 |
| 16–20 GB | 65536 | 65536 | 65536 |
| 24 GB trở lên | 204800 | 204800 | 204800 |

Đây là cấu hình khởi điểm cho một GPU. Dung lượng trống, pack và RAM ảnh hưởng đến khả năng nạp model. Máy dưới 8 GB VRAM có thể không nạp được Qwen4. Nếu hết VRAM, giảm `MAX_CONTEXT` trong launcher Windows đã tạo hoặc chạy `MAX_CONTEXT=16384 bash ~/basalt/start_qwen4.sh`. Bộ cài chọn `--ple-io direct` dưới 46 GiB RAM khả dụng theo hệ điều hành và `ram` từ ngưỡng đó. Dùng `--kv k8v4` không ép bật streaming. Giữ nguyên bản cài đang hoạt động khi thử GPU khác bằng cách cài sang thư mục riêng.

Kiểm tra GPU, driver, binary dự kiến và context mà không cài đặt, từ thư mục gốc repo:

```powershell
.\windows\Install-Basalt-Windows.ps1 -CheckOnly
```

```bash
bash ubuntu/install_basalt_ubuntu.sh --check
```

Các lệnh này không nạp model. Kiểm thử mô phỏng nằm ở `tests/windows-profiles.ps1` và `tests/ubuntu-profiles.sh`.

---

## 3. Chuẩn bị công cụ nền tảng (Dành cho máy mới tinh)

### Trên Windows 10 / 11 (RTX 30/40/50)
Mở **PowerShell (Run as Administrator)** và chạy lần lượt các lệnh sau:

```powershell
# 1. Mở khóa chạy script PowerShell nội bộ
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force

# 2. Cài đặt VC++ 2015-2022 Redistributable & Miniconda3 qua winget
winget install -e --id Microsoft.VCRedist.2015+.x64 --accept-package-agreements --accept-source-agreements
winget install -e --id Anaconda.Miniconda3 --accept-package-agreements --accept-source-agreements
```
* Đảm bảo đã cài đặt **NVIDIA Game Ready / Studio Driver >= 580** (hỗ trợ CUDA 13). Kiểm tra bằng lệnh `nvidia-smi`.
* Sau khi cài Miniconda, mở cửa sổ **Anaconda PowerShell Prompt** và chạy `conda init powershell`, rồi khởi động lại PowerShell.

### Trên Ubuntu 24.04 LTS (RTX 50)
```bash
sudo apt update && sudo apt install -y curl wget unzip git python3 python3-venv
# Kiểm tra NVIDIA Driver (>= 580 cho CUDA 13 trên Ubuntu)
nvidia-smi
```

---

## 4. Cài đặt & Sử dụng nhanh (One-Click)

### A. Trên Windows (RTX 30/40/50)

**Bước 1: Chạy trình cài đặt tự động**
Copy thư mục `windows` (hoặc giải nén vào `E:\basalt`), mở PowerShell và chạy:
```powershell
cd E:\basalt
.\Install-Basalt-Windows.ps1 -InstallDir "E:\basalt"
```
Script sẽ tự động:
1. Kiểm tra GPU, VRAM, RAM hệ thống và dung lượng ổ cứng trống.
2. Tạo môi trường Conda `basalt` với **Python 3.12**.
3. Tải và kiểm tra SHA-256 gói Basalt phù hợp, cài phụ thuộc Python của server.
4. Tự động tải gói wheel CUDA 13 (`nvidia-cublas`, `nvidia-cuda-runtime`) và trích xuất các file `cublas64_13.dll`, `cublasLt64_13.dll`, `cudart64_13.dll` đặt thẳng vào `E:\basalt\bin\` (không cần cài bộ CUDA Toolkit nặng hàng chục GB).
5. Tạo `Start-Qwen4.bat` trong thư mục cài đặt theo VRAM thực tế.
6. Tải model từ Hugging Face vào `models` và kiểm tra SHA-256 trước khi đổi tên file `.part` thành `.basalt`. RTX 30 dùng Heretic Q4_K_S-MTP (37,7 GB). RTX 40 và 50 dùng NVFP4 (34,4 GB).
7. Tích hợp Auto Sync Context cho tài khoản Windows đang cài nếu có Strata Desktop. Dùng `-SkipStrataIntegration` để bỏ qua bước này. Các chế độ `-ModelOnly` và `-CheckOnly` không thay đổi lối tắt.

**Bước 2. Máy đã cài hoặc cần tải tiếp**

Nếu đã có file `.basalt` khác rỗng ngay trong `models`, bộ cài giữ nguyên và bỏ qua tải, không kiểm tra lại nội dung model riêng. Nếu mạng gián đoạn, bộ cài thử tối đa 5 lần. Giữ file `.part` và chạy từ thư mục chứa script với cùng đường dẫn cài đặt để tiếp tục mà không thay đổi Conda, launcher hay API key.

```powershell
.\Install-Basalt-Windows.ps1 -InstallDir "E:\basalt" -ModelOnly
```

Để tự chọn model khi cài mới, thêm `-SkipModelDownload`. Để xem trước model theo GPU, dùng `-CheckOnly`.

**Bước 3: Khởi động Server & Test**
- Click đúp **`Start-Qwen4.bat`** để mở Server ở cổng `8080` (tích hợp sẵn Web UI tại `http://localhost:8080`).
- Test từ dòng lệnh bằng **`ask.bat`**:
  ```powershell
  .\ask.bat "Viết đoạn HTML dùng Three.js quay một khối lập phương 3D"
  .\ask.bat --notk "Viết hàm Python kiểm tra số nguyên tố"   # Tắt suy luận (Thinking off)
  ```

---

### B. Trên Ubuntu 24.04 (RTX 50)

Bộ cài dùng lại `.venv` tương thích hoặc ưu tiên `python3` từ 3.12 trở lên, kể cả 3.14. Nếu thiếu hỗ trợ tạo môi trường ảo, bộ cài dùng gói `python3-venv` của Ubuntu. Giữ file `python-env.sh` cùng thư mục với các script.

```bash
cd ubuntu
chmod +x install_basalt_ubuntu.sh start_qwen4.sh ask.sh
./install_basalt_ubuntu.sh ~/basalt
cd ~/basalt
```
Bộ cài tự tải [NVFP4 cho RTX 50](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) (34,4 GB) hoặc [Heretic Q4_K_S-MTP cho RTX 3060/3090](https://huggingface.co/ristiisa/Qwen4-35B-A3B-Heretic-Q4_K_S-Basalt-Ampere) (37,7 GB). Nếu thư mục models đã có file `.basalt` khác rỗng, bộ cài giữ nguyên và bỏ qua tải. Để tự chọn model, dùng `SKIP_MODEL_DOWNLOAD=1 bash install_basalt_ubuntu.sh ~/basalt`.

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
| Thiếu `cublas64_13.dll` hoặc `cudart64_13.dll` khi chạy `basalt.exe` | Máy chưa có CUDA 13 Runtime DLLs cạnh file thực thi | Chạy `Install-Basalt-Windows.ps1` (tự động trích DLL từ pip wheel `nvidia-cublas` vào thư mục `bin\`) |
| `[server] error: Python 3.12 or newer is required` | Môi trường `(base)` của Conda đang dùng Python 3.10/3.11 | Kích hoạt đúng môi trường Python 3.12: `conda activate basalt` |
| `ModuleNotFoundError: No module named 'regex'` (ngắt kết nối ở câu hỏi đầu tiên) | Môi trường Python 3.12 mới tạo thiếu thư viện tokenizer/template | Chạy `pip install regex tokenizers jinja2 pillow numpy safetensors tiktoken pyyaml requests` |
| Tốc độ trên RTX 3090 tụt xuống **~14 tok/s** (thay vì 150–220 tok/s) | Lỗi nghẽn IOPS `FILE_FLAG_NO_BUFFERING` trên Windows khi dùng `--ple-io direct` hoặc ổ cứng chậm | Đặt biến môi trường `set BASALT_PLE_CACHED=1` và chuyển sang `--ple-io ram` (nếu RAM >= 48GB) hoặc đặt model trên SSD NVMe |
| Lỗi `'utf-8' codec can't decode byte 0xf9` khi gọi từ Windows PowerShell 5.1 | `Invoke-RestMethod` của PS 5.1 gửi chuỗi tiếng Việt theo ANSI thay vì UTF-8 | Sử dụng công cụ `ask.bat` đi kèm trong repo (đã ép mảng byte UTF-8 và chạy streaming) |
| Server load model thành công nhưng crash ngay khi gửi tin nhắn đầu tiên trên RTX 3090/3060 | Dùng nhầm bản pack `.basalt` nén `hc_fp8` (chỉ dành cho RTX 40/50-series) hoặc tràn VRAM | Trên dòng RTX 30-series (`sm_86`), chỉ dùng pack chuyển từ GGUF (`UD-IQ3_XXS`, `UD-Q3_K_XL`, `Q4_K_S`); nếu tràn VRAM ở 200K context hãy giảm `MAX_CONTEXT` hoặc tắt bớt ứng dụng ăn VRAM nền |


## Auto Sync Context cho Strata Desktop trên Windows

Bộ cài Windows tự tìm Strata tại `%LOCALAPPDATA%\Programs\Strata` và `%ProgramFiles%\Strata`. Nếu có, bộ cài sao lưu lối tắt gốc và tích hợp launcher vào Start Menu và Desktop của người dùng hiện tại. Lối tắt tùy chỉnh được giữ nguyên. Chạy bộ cài bằng tài khoản sẽ dùng Strata. Lựa chọn `-SkipStrataIntegration` không gỡ tích hợp đã có.

Nếu chưa cài Strata, Basalt vẫn cài bình thường. Sau khi cài Strata, chạy `.\Install-StrataLauncher.ps1` từ thư mục cài Basalt hoặc chạy lệnh dưới từ thư mục gốc repo. Với đường dẫn tùy chỉnh, thêm `-StrataExe "D:\Apps\Strata\strata-desktop.exe"`.

```powershell
.\windows\Install-StrataLauncher.ps1
```

Thoát hẳn Strata, kể cả ở khay hệ thống. Mở lại bằng lối tắt **Strata** trên Desktop hoặc Start Menu. Mở trực tiếp file exe, lối tắt ghim cũ hoặc bật lại cửa sổ khi Strata còn chạy sẽ bỏ qua đồng bộ. Nếu cập nhật Strata ghi đè lối tắt, chạy lại lệnh cài launcher.

Bạn cần thêm kết nối Basalt trong Strata một lần. Launcher không tạo provider hoặc sao chép API key từ Basalt. Launcher truy vấn song song các provider tùy chỉnh có tên `basalt` hoặc bắt đầu bằng `basalt-`, `basalt_`, `basalt.` hay `basalt `. Dùng Base URL của API (ví dụ `http://localhost:8080/v1`). Chỉ cấu hình địa chỉ bạn tin cậy. Khóa được gửi tới chính endpoint đó, không theo chuyển hướng. Launcher cập nhật `contextMax` theo ID chính xác của từng model. Khi server offline, từ chối khóa, không trả giới hạn hoặc trả ID khác, giá trị cũ được giữ nguyên. Thời gian chờ mặc định là 4 giây mỗi server. Không thay đổi cấu hình engine hoặc ngưỡng compact của Strata.

Xem trước kết quả mà không sửa cấu hình hoặc mở ứng dụng, xem log lần khởi động gần nhất và khôi phục lối tắt nếu cần:

```powershell
.\windows\Start-Strata.ps1 -CheckOnly
Get-Content "$env:LOCALAPPDATA\Basalt-Qwen4\StrataLauncher\last-sync.log"
# Chỉ chạy lệnh dưới khi muốn gỡ tích hợp lối tắt
.\windows\Install-StrataLauncher.ps1 -Restore
```
