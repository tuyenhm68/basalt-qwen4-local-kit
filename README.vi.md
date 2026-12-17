# Basalt Qwen4-35B-A3B

**Tiếng Việt** · [English](README.md)

Bộ cài này chạy Qwen4-35B-A3B trên máy có GPU NVIDIA. Bộ cài chọn bản Basalt và model theo GPU đầu tiên mà `nvidia-smi` liệt kê, sau đó tạo lệnh khởi động theo dung lượng VRAM.

**Windows** — Nhấp đúp `install.bat` để cài đặt. Sau đó, mỗi lần sử dụng chỉ cần mở `start.bat`.

**Ubuntu** — Cài một lần bằng `bash install.sh`. Sau đó chạy `bash start.sh` mỗi khi cần sử dụng.

Dùng `http://127.0.0.1:8080/v1` trên cùng máy hoặc `http://IP_LAN:8080/v1` từ máy khác trong mạng. Cả hai dùng `MY_API_KEY`. Launcher không mở tunnel Internet. Basalt lắng nghe trên mọi giao diện mạng, vì vậy chỉ cho phép truy cập từ mạng tin cậy trong tường lửa.

## Trước khi cài

- Dùng Windows 10/11 x64 hoặc Ubuntu 24.04 x86-64 với driver NVIDIA R580 trở lên cho CUDA 13. Chạy `nvidia-smi` để kiểm tra.
- Dành ít nhất 38 GiB trống cho model và thêm dung lượng cho môi trường Python, thư viện CUDA và file tạm.
- Chạy các lệnh cài đặt từ thư mục gốc của repo.

```sh
git clone https://github.com/tuyenhm68/basalt-qwen4-local-kit.git
cd basalt-qwen4-local-kit
```

| Hệ điều hành | GPU | Compute capability | Basalt | Model tự tải |
|---|---|---|---|---|
| Windows, Ubuntu | RTX 30 | 8.6 | [Ampere v0.7.2-ampere.1](https://github.com/dunkman/Basalt-Ampere/releases/tag/v0.7.2-ampere.1) | [Heretic Q4_K_S-MTP](https://huggingface.co/ristiisa/Qwen4-35B-A3B-Heretic-Q4_K_S-Basalt-Ampere) · 37.7 GB |
| Windows | RTX 40 | 8.9 | [Ada v0.7.3-ada.5](https://github.com/KurrynDev13/Basalt-Ada/releases/tag/v0.7.3-ada.5) | [NVFP4](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) · 34.4 GB |
| Windows, Ubuntu | RTX 50 | 12.0 | [Basalt v0.7.3](https://github.com/jesdga95/basalt/releases/tag/v0.7.3) | [NVFP4](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) · 34.4 GB |

**Khóa API.** Server mặc định lắng nghe trên mọi giao diện mạng (`0.0.0.0:8080`). Các ví dụ bên dưới tạo khóa ngẫu nhiên khi cài mới. Nếu đã có khóa, hãy dùng lại khóa đó để các ứng dụng đang kết nối tiếp tục hoạt động. Không dùng giá trị mẫu `CHANGE-ME-BEFORE-LAN-USE` trên mạng LAN.

## Windows

### Cài đặt bằng cách nhấp đúp

1. Nếu tải bản ZIP, hãy giải nén toàn bộ trước khi chạy.
2. Nhấp đúp `install.bat` ở thư mục gốc repo. Chấp thuận yêu cầu của Windows nếu bạn tin cậy bộ cài. Giữ cửa sổ mở trong lúc tải model.
3. Nếu tải bị gián đoạn, chạy lại `install.bat` để tải tiếp.
4. Khi cài xong, nhấp đúp `start.bat` để chạy Basalt và Control Panel. Giữ cửa sổ này mở.

Thư mục chứa `install.bat` cũng là thư mục cài Basalt. Hãy giải nén repo vào ổ đĩa còn đủ chỗ và giữ lại thư mục này sau khi cài. Model nằm trong `.\models`. Nếu đã cài ở nơi khác, dùng `-InstallDir "$HOME\basalt"` khi cập nhật hoặc tải model để tiếp tục dùng bản cũ. Bộ cài không tự di chuyển dữ liệu.

Bộ cài tạo khóa API ngẫu nhiên cho bản cài mới và dùng lại khóa hiện có khi cài lại. Bạn có thể xem `MY_API_KEY` trong `kit/Start-Qwen4.bat`. Hãy giữ bí mật khóa này.

### Cài đặt bằng PowerShell (tùy chọn)

Để chỉ định khóa API khi cài mới, mở PowerShell tại thư mục gốc repo. Ví dụ dưới đây tạo khóa mới. Thay `([guid]::NewGuid().ToString("N"))` bằng khóa của bạn nếu cần.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\windows\Install-Basalt-Windows.ps1 -SkipStrataIntegration -ApiKey ([guid]::NewGuid().ToString("N"))
```

Chỉ chạy lệnh này nếu bạn tin cậy mã nguồn đã tải. `-ExecutionPolicy Bypass` chỉ áp dụng cho tiến trình PowerShell mới và không thay đổi chính sách đã lưu. Nếu máy vẫn chặn script, kiểm tra `Get-ExecutionPolicy -List` và liên hệ quản trị viên nếu tổ chức áp dụng Group Policy.

Sau khi kiểm tra GPU và driver, script chỉ cài thành phần còn thiếu. Script tải [Visual C++ Redistributable x64](https://aka.ms/vc14/vc_redist.x64.exe) từ Microsoft và [Miniconda x64](https://repo.anaconda.com/miniconda/Miniconda3-latest-Windows-x86_64.exe) từ Anaconda, rồi kiểm tra chữ ký số trước khi chạy. Không cần WinGet. Windows có thể yêu cầu quyền quản trị khi cài Visual C++. Nếu có thông báo cần khởi động lại, hãy khởi động lại Windows rồi chạy lại bộ cài.

Miniconda được cài riêng cho người dùng hiện tại trong `$env:USERPROFILE\miniconda3`, không thay Python mặc định và không thêm thư mục Python vào `PATH`. Script tạo môi trường `basalt` với Python 3.12, cài các DLL CUDA 13, tải model và tạo launcher.

Khi tạo môi trường mới, bộ cài chỉ tải Python 3.12, pip và các gói phụ thuộc từ `conda-forge` cho bước này. Cấu hình kênh Conda của bạn được giữ nguyên. Nếu gặp lỗi `CondaToSNonInteractiveError` với bản cài cũ, hãy cập nhật repo rồi chạy lại `install.bat`. Không cần gỡ Miniconda.

Bộ cài tìm `CONDA_EXE`, sau đó kiểm tra `PATH` và các thư mục cài Miniconda, Anaconda hoặc Miniforge thông dụng. Nếu cài ở nơi khác, đặt biến `$env:CONDA_EXE` trỏ tới tệp thực thi trước khi chạy bộ cài.

Khi cài đầy đủ, script chạy `conda init --user` cho CMD và PowerShell của người dùng hiện tại. Dùng `-SkipCondaInit` để giữ nguyên cấu hình shell. `-CheckOnly` và `-ModelOnly` không khởi tạo Conda.

Không bắt buộc kiểm tra Conda. Nếu muốn kiểm tra, mở cửa sổ CMD hoặc PowerShell mới và chạy `conda --version` và `conda env list`. Không cần chạy lại `conda init --user` mỗi khi khởi động máy.

### Tùy chọn cài đặt

| Tùy chọn | Tác dụng |
|---|---|
| `-CheckOnly` | Xem GPU, context, model và thành phần còn thiếu mà không tải hay cài đặt. |
| `-ModelOnly` | Chỉ tải hoặc tải tiếp model, giữ nguyên môi trường và launcher. |
| `-InstallDir` | Mặc định là thư mục gốc repo. |
| `-SkipModelDownload` | Dùng model riêng. Đặt file `.basalt` trong `.\models`. |
| `-Port 8080` | Chọn cổng HTTP. |
| `-OpenFirewall` | Mở cổng TCP trên mạng Private và Domain. Cần quyền quản trị. |

Launcher Windows mặc định bật nhận ảnh bằng `--vision dynamic`. Nếu model riêng của bạn thiếu `vision/mmproj`, hãy bỏ `--vision dynamic` khỏi launcher.

## Ubuntu

### 1. Cài đặt bằng một lệnh

Giải nén toàn bộ repo, mở Terminal tại thư mục gốc và chạy bằng tài khoản thường trên Ubuntu 24.04 trở lên (x86-64). Cần có driver NVIDIA R580 trở lên và kết nối Internet.

```bash
bash install.sh
```

Script tự cài các gói hệ thống còn thiếu bằng APT. Ubuntu có thể yêu cầu mật khẩu `sudo`. Không cần cài riêng Python, pip hoặc CUDA Toolkit. Script tạo môi trường `.venv` với Python 3.12 trở lên, kiểm tra Basalt và thư viện CUDA rồi tải model phù hợp. Nếu mất kết nối, chạy `bash install.sh` để tải tiếp.

Basalt được cài ngay trong thư mục chứa `start.sh`. Hãy giải nén repo vào ổ đĩa còn đủ chỗ và giữ lại thư mục này sau khi cài. Khóa API ngẫu nhiên được lưu trong `./.basalt-config` với quyền `600`. Khi cài lại, script giữ khóa và cấu hình hiện có, thay khóa mẫu nếu còn. Dùng `API_KEY` hoặc `PORT` để ghi đè. Không chia sẻ tệp cấu hình.

Trên máy đã cài trong repo, chạy `git pull` rồi `bash start.sh`. Script giữ khóa hợp lệ và tự tạo khóa mới nếu thiếu, trống hoặc còn giá trị mẫu. Khi có thông báo tạo khóa mới, dùng **Copy key** trong Control Panel để cập nhật ứng dụng khách.

- Chỉ kiểm tra máy: `bash install.sh --check`.
- Cài vào thư mục khác: `bash install.sh "/mnt/ssd/Basalt"`. Chạy các script trong thư mục đã chọn.
- Dùng model có sẵn: `SKIP_MODEL_DOWNLOAD=1 bash install.sh` rồi đặt tệp `.basalt` vào `./models/`.

Nếu đã cài ở `~/basalt`, chạy `bash install.sh ~/basalt` để tiếp tục dùng thư mục đó. Lệnh cài mặc định không di chuyển dữ liệu cũ.

### 2. Khởi động Basalt và Control Panel

```bash
bash start.sh
```

## Tải tiếp model

Cả hai bộ cài thử tối đa 5 lần. Giữ file `.part` và chạy lệnh tương ứng bên dưới từ repo với đúng thư mục cài ban đầu. File chỉ được đổi sang `.basalt` sau khi khớp kích thước và SHA-256. Nếu thư mục `models` đã có file `.basalt` khác rỗng, bộ cài bỏ qua tải và không xác minh lại file đó.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\windows\Install-Basalt-Windows.ps1 -ModelOnly
```

```bash
bash install.sh
```

## Sao chép qua SSH trên Ubuntu

Kết nối SSH trực tiếp từ Windows Terminal. Dùng phím tắt trong cửa sổ đang chạy `bash start.sh` hoặc mở phiên SSH thứ hai tại cùng thư mục để chạy lệnh độc lập. Các lệnh này không khởi động thêm server và không cần chuyển tiếp cổng.

| Nội dung | Phím tắt | Lệnh độc lập |
|---|---|---|
| API key | Enter | `bash start.sh key` |
| URL API mạng LAN | C rồi Enter | `bash start.sh url` |
| Model ID đầu tiên | M rồi Enter | `bash start.sh model` |

Đợi Basalt sẵn sàng trước khi lấy Model ID. Lệnh độc lập đọc cấu hình hiện tại. Nếu bạn đặt biến môi trường riêng khi khởi động, hãy dùng phím tắt trong phiên đó.

OSC 52 gửi dữ liệu tới clipboard của máy đang mở SSH. Kiểm tra bằng cách dán vì terminal không xác nhận kết quả. Dùng SSH tương tác có TTY, ngoài tmux và screen. Tránh ghi log phiên vì dữ liệu OSC 52 có thể được giải mã. **K rồi Enter** hiển thị khóa trực tiếp trên màn hình.

## Control Panel nội bộ

Khi chạy `start.bat` hoặc `bash start.sh`, mở **đường dẫn riêng** ở dòng `Control Panel (rieng tu)` trong terminal. Sao chép cả phần sau dấu `#`. Đường dẫn này cho phép lấy API key, vì vậy đừng chia sẻ hoặc chụp màn hình dòng này. F5 giữ phiên trong cùng tab. Khi khởi động lại server, mở liên kết mới.

- Dùng **Copy URL** trên máy chủ hoặc **Copy LAN URL** cho máy khác trong mạng. Khi chọn IP LAN, liên kết **Basalt UI · LAN** cũng đổi theo.
- Bấm **Copy key** để lấy API key của Basalt. Khi danh sách model hiện ra, chọn model rồi bấm **Copy ID**.
- Trong **Basalt Admin**, bấm **Open Basalt UI** để tự đăng nhập trong tab mới. Nếu trình duyệt chặn cửa sổ bật lên, hãy cho phép trang Control Panel mở tab. Tab quản trị dùng mã phiên tạm, proxy nội bộ gắn Admin key khi gọi Basalt. Khi mở trực tiếp qua cổng 8080 hoặc LAN, bấm **Copy Admin key**, dán vào **API KEY** rồi bấm **Connect**.
- Panel chỉ lắng nghe tại `127.0.0.1:8089`. Nếu cổng này bận, Basalt vẫn chạy. Không cần cổng 8088 hay tunnel Internet.

Nếu dùng Windows để SSH vào Ubuntu, kết nối bằng `ssh -L 8089:127.0.0.1:8089 user@IP_UBUNTU`, chạy `bash start.sh` rồi mở liên kết riêng trên Windows. Chỉ cần chuyển tiếp cổng 8089 để dùng Control Panel và **Open Basalt UI**. Dùng IP LAN của Ubuntu cho API trên Windows.

## API

Mở [Basalt UI](http://localhost:8080/), nhập giá trị khóa rồi bấm **Connect**. Chỉ dán giá trị, bỏ tiền tố `Bearer` và phần khai báo biến. Khi đổi cổng, nhớ cập nhật URL.

| Mục | Giá trị mặc định |
|---|---|
| OpenAI Base URL | `http://localhost:8080/v1` |
| Chat Completions | `POST /v1/chat/completions` |
| Model ID và context | `GET /v1/models` |
| Anthropic Base URL | `http://localhost:8080` |
| Anthropic Messages | `POST /v1/messages` |

## Context mặc định theo VRAM

| VRAM | Windows RTX 30/40 | Windows RTX 50 | Ubuntu RTX 30/50 |
|---|---:|---:|---:|
| 4–6 GB | 8192 | 8192 | 8192 |
| 8–10 GB | 16384 | 32768 | 32768 |
| 12 GB | 32768 | 32768 | 65536 |
| 16–20 GB | 65536 | 65536 | 65536 |
| ≥ 24 GB | 204800 | 204800 | 204800 |

Các mức trên là số token khởi điểm cho một GPU. Máy dưới 8 GB VRAM có thể không nạp được model. Bộ cài chọn `--ple-io direct` khi hệ điều hành báo dưới 46 GiB RAM và `ram` từ ngưỡng đó. Khi đổi kiến trúc GPU, nên cài sang thư mục khác để tránh dùng nhầm binary cũ.

<a id="troubleshooting"></a>
## Xử lý sự cố

| Triệu chứng | Cách xử lý |
|---|---|
| `401`, `403` | Đối chiếu khóa của client với `MY_API_KEY` trên đúng server. |
| Không thấy model | Kiểm tra thư mục `models`. Nếu chỉ có file `.part`, chạy lệnh tải tiếp. |
| Hết VRAM | Giảm `MAX_CONTEXT` trong launcher Windows hoặc chạy `MAX_CONTEXT=16384 bash start.sh`. Trên RTX 30, chọn pack tương thích Ampere. |
| `k8v4` báo lỗi streaming | Bỏ `--kv-resident` khỏi launcher cũ. |
| Thiếu DLL CUDA hoặc module Python | Kiểm tra driver, phiên bản Python và môi trường đã cài. Chạy lại bộ cài với khóa cũ để bổ sung phụ thuộc. |
| `Bad substitution` | Chạy script bằng Bash. |
| Đọc model chậm | Đặt model trên SSD NVMe. Nếu đủ RAM, thử `PLE_IO=ram`. |

## Kiểm thử

Các bài thử trong [tests/](tests/) kiểm tra lựa chọn GPU, tải tiếp và xác minh model bằng dữ liệu mô phỏng. Chúng không đo tốc độ sinh token trên GPU thật.
