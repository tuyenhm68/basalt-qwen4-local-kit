# Basalt Qwen4-35B-A3B

**Tiếng Việt** · [English](README.md)

Bộ cài này chạy Qwen4-35B-A3B trên máy có GPU NVIDIA. Bộ cài chọn bản Basalt và model theo GPU đầu tiên mà `nvidia-smi` liệt kê, sau đó tạo lệnh khởi động theo dung lượng VRAM. Bạn có thể dùng giao diện web, hỏi đáp từ terminal hoặc kết nối ứng dụng qua API.

[Windows](#windows) · [Ubuntu](#ubuntu) · [Cloudflare](#cloudflare) · [Auto Update](#update) · [API](#api) · [Xử lý sự cố](#troubleshooting)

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
3. Cửa sổ tự đóng sau khi cài thành công. Để chạy server, nhấp đúp `Start-Qwen4.bat` bên cạnh `install.bat`. Nếu gặp lỗi, cửa sổ sẽ giữ nguyên thông báo. Sau khi kết nối mạng ổn định, chạy lại `install.bat` để tiếp tục tải model.

Thư mục chứa `install.bat` cũng là thư mục cài Basalt. Hãy giải nén repo vào ổ đĩa còn đủ chỗ và giữ lại thư mục này sau khi cài. Model nằm trong `.\models`. Nếu đã cài ở nơi khác, dùng `-InstallDir "$HOME\basalt"` khi cập nhật hoặc tải model để tiếp tục dùng bản cũ. Bộ cài không tự di chuyển dữ liệu.

Bộ cài tạo khóa API ngẫu nhiên cho bản cài mới và dùng lại khóa hiện có khi cài lại. Bạn có thể xem `MY_API_KEY` trong `Start-Qwen4.bat`. Hãy giữ bí mật khóa này.

### Cài đặt bằng PowerShell (tùy chọn)

Để chỉ định khóa API khi cài mới, mở PowerShell tại thư mục gốc repo. Ví dụ dưới đây tạo khóa mới. Thay `([guid]::NewGuid().ToString("N"))` bằng khóa của bạn nếu cần.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\windows\Install-Basalt-Windows.ps1 -ApiKey ([guid]::NewGuid().ToString("N"))
```

Chỉ chạy lệnh này nếu bạn tin cậy mã nguồn đã tải. `-ExecutionPolicy Bypass` chỉ áp dụng cho tiến trình PowerShell mới và không thay đổi chính sách đã lưu. Nếu máy vẫn chặn script, kiểm tra `Get-ExecutionPolicy -List` và liên hệ quản trị viên nếu tổ chức áp dụng Group Policy.

Sau khi kiểm tra GPU và driver, script chỉ cài thành phần còn thiếu. Script tải [Visual C++ Redistributable x64](https://aka.ms/vc14/vc_redist.x64.exe) từ Microsoft và [Miniconda x64](https://repo.anaconda.com/miniconda/Miniconda3-latest-Windows-x86_64.exe) từ Anaconda, rồi kiểm tra chữ ký số trước khi chạy. Không cần WinGet. Windows có thể yêu cầu quyền quản trị khi cài Visual C++. Nếu có thông báo cần khởi động lại, hãy khởi động lại Windows rồi chạy lại bộ cài.

Miniconda được cài riêng cho người dùng hiện tại trong `$env:USERPROFILE\miniconda3`, không thay Python mặc định và không thêm thư mục Python vào `PATH`. Script tạo môi trường `basalt` với Python 3.12, cài các DLL CUDA 13, tải model và tạo launcher.

Khi tạo môi trường mới, bộ cài chỉ tải Python 3.12, pip và các gói phụ thuộc từ `conda-forge` cho bước này. Cấu hình kênh Conda của bạn được giữ nguyên. Nếu gặp lỗi `CondaToSNonInteractiveError` với bản cài cũ, hãy cập nhật repo rồi chạy lại `install.bat`. Không cần gỡ Miniconda.

Bộ cài tìm `CONDA_EXE`, sau đó kiểm tra `PATH` và các thư mục cài Miniconda, Anaconda hoặc Miniforge thông dụng. Nếu cài ở nơi khác, đặt biến `$env:CONDA_EXE` trỏ tới tệp thực thi trước khi chạy bộ cài.

Khi cài đầy đủ, script chạy `conda init --user` cho CMD và PowerShell của người dùng hiện tại. Dùng `-SkipCondaInit` để giữ nguyên cấu hình shell. `-CheckOnly` và `-ModelOnly` không khởi tạo Conda. Launcher và trình cập nhật dùng `Find-Conda.ps1` nên không cần kích hoạt môi trường thủ công.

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

### Khởi động và thử chat

Launcher Windows mặc định bật nhận ảnh bằng `--vision dynamic`. Nếu model riêng của bạn thiếu `vision/mmproj`, hãy bỏ `--vision dynamic` khỏi launcher.

```powershell
& ".\Start-Qwen4.bat"
```

Giữ cửa sổ server mở. Trong cửa sổ PowerShell thứ hai, thử hỏi bằng tiếng Việt. Dùng `--notk` để tắt suy luận.

```powershell
& ".\ask.bat" "Xin chao"
& ".\ask.bat" --notk "Giai thich MoE trong mot cau"
```

## Ubuntu

### 1. Cài đặt bằng một lệnh

Giải nén toàn bộ repo, mở Terminal tại thư mục gốc và chạy bằng tài khoản thường trên Ubuntu 24.04 trở lên (x86-64). Cần có driver NVIDIA R580 trở lên và kết nối Internet.

```bash
bash install.sh
```

Script tự cài các gói hệ thống còn thiếu bằng APT. Ubuntu có thể yêu cầu mật khẩu `sudo`. Không cần cài riêng Python, pip hoặc CUDA Toolkit. Script tạo môi trường `.venv` với Python 3.12 trở lên, kiểm tra Basalt và thư viện CUDA rồi tải model phù hợp. Nếu mất kết nối, chạy lại cùng lệnh để tải tiếp.

Basalt được cài ngay trong thư mục chứa `install.sh`. Hãy giải nén repo vào ổ đĩa còn đủ chỗ và giữ lại thư mục này sau khi cài. Khóa API ngẫu nhiên được lưu trong `./.basalt-config` với quyền `600`. Khi cài lại, script giữ khóa và cấu hình hiện có, thay khóa mẫu nếu còn. Dùng `API_KEY` hoặc `PORT` để ghi đè. Không chia sẻ tệp cấu hình.

- Chỉ kiểm tra máy: `bash install.sh --check`.
- Cài vào thư mục khác: `bash install.sh "/mnt/ssd/Basalt"`. Chạy các script trong thư mục đã chọn.
- Dùng model có sẵn: `SKIP_MODEL_DOWNLOAD=1 bash install.sh` rồi đặt tệp `.basalt` vào `./models/`.

Nếu đã cài ở `~/basalt`, chạy `bash install.sh ~/basalt` để tiếp tục dùng thư mục đó. Lệnh cài mặc định không di chuyển dữ liệu cũ.

### 2. Khởi động và thử chat

```bash
bash ./start_qwen4.sh
```

Mở terminal thứ hai để gửi câu hỏi.

```bash
bash ./ask.sh "Xin chao"
bash ./ask.sh --notk "Giai thich MoE trong mot cau"
```

## Tải tiếp model

Cả hai bộ cài thử tối đa 5 lần. Giữ file `.part` và chạy lệnh tương ứng bên dưới từ repo với đúng thư mục cài ban đầu. File chỉ được đổi sang `.basalt` sau khi khớp kích thước và SHA-256. Nếu thư mục `models` đã có file `.basalt` khác rỗng, bộ cài bỏ qua tải và không xác minh lại file đó.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\windows\Install-Basalt-Windows.ps1 -ModelOnly
```

```bash
bash ./download_model.sh
```

<a id="cloudflare"></a>
## Xuất URL qua Cloudflare

Tính năng chia sẻ **mặc định tắt**. Trong thư mục cài đặt, nhấp đúp `Export-URL.bat` trên Windows hoặc chạy `bash export_url.sh` trên Ubuntu. Lần đầu sử dụng, script tải thư viện HTTP và [cloudflared có kiểm tra SHA-256](https://github.com/cloudflare/cloudflared/releases/tag/2026.12.0) vào `~/.basalt-share`. Bạn không cần mở cổng trên modem.

Trên Windows, nhấp đúp `Export-URL.bat` rồi chọn Quick hoặc Named. Nếu Basalt chưa chạy, công cụ mở `Start-Qwen4.bat` trong cùng cửa sổ với cấu hình LAN hiện tại và chờ tối đa 5 phút. Nhấn S rồi Enter để dừng tunnel và server do công cụ khởi động. Server đã chạy từ trước vẫn hoạt động. Các mục kiểm tra, xem trạng thái và dừng không khởi động Basalt.

Trên Ubuntu, chạy `bash export_url.sh` để mở thẳng Quick Tunnel. Ngoài phiên SSH, terminal tương tác hiển thị URL cùng khóa Internet vừa tạo. Nhấn **Enter** để sao chép khóa bằng `wl-copy` hoặc `xclip`, hoặc chọn khóa để sao chép thủ công. Khóa đặt sẵn chỉ hiện khi nhấn **K** rồi Enter. Tránh chia sẻ màn hình có khóa. Với Named Tunnel, dùng `bash export_url.sh named --start --hostname ai.example.com`. Script dùng lại server đang chạy hoặc khởi động Basalt như bình thường (bao gồm truy cập LAN) và chờ tối đa 5 phút. Nhấn S rồi Enter để dừng chia sẻ. Script chỉ tắt server do chính nó khởi động.

Chạy `bash export_url.sh check` hoặc `Export-URL.bat check` để kiểm tra xác thực và danh sách model mà không mở tunnel. Nếu kết nối bị từ chối, hãy giữ Basalt chạy ở cửa sổ khác và kiểm tra cổng server (mặc định 8080). Đặt `BASALT_LOCAL_PORT` nếu dùng cổng khác.

| Lựa chọn | Mục đích | Cấu hình ứng dụng |
|---|---|---|
| 1. [Quick Tunnel](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) | Thử nghiệm với URL tạm, không cần tên miền hay tài khoản. URL đổi sau mỗi lần khởi động. | Đặt `"stream": false`. Quick Tunnel không hỗ trợ SSE. |
| 2. [Named Tunnel](https://developers.cloudflare.com/tunnel/get-started/) | URL cố định trên tên miền do Cloudflare quản lý. Nên dùng khi cần nhận từng phần câu trả lời. | Hỗ trợ cả `"stream": true` và phản hồi JSON thông thường. |

### Control Panel của Local Kit

Khởi động Export URL trong terminal tương tác. Sau khi xác minh đường dẫn công khai, mở **liên kết Control Panel riêng tư** in trong terminal, bao gồm cả phần sau dấu `#`. Giao diện riêng chạy tại `127.0.0.1:18089`. Ai có liên kết và truy cập được cổng này có thể lấy cả hai khóa và điều khiển phiên. Giữ kín liên kết, tránh ghi log terminal và mở lại liên kết đầy đủ sau khi tải lại trang. Không trỏ Cloudflare vào cổng này.

**SSH từ Windows vào Ubuntu.** Mở Windows Terminal và chuyển tiếp hai cổng trước khi chạy Export URL trên Ubuntu. Thay HOST và đường dẫn theo máy của bạn.

```sh
ssh -L 127.0.0.1:18089:127.0.0.1:18089 -L 127.0.0.1:8080:127.0.0.1:8080 tuyenhm@HOST
cd ~/Downloads/basalt-qwen4-local-kit
bash export_url.sh
```

Mở liên kết vừa in trên trình duyệt Windows. Cổng thứ hai chỉ dùng cho **Open UI**. Thay cả hai số 8080 bằng cổng Basalt đã cấu hình. Nếu cổng đó đang bận trên Windows, bỏ phần chuyển tiếp thứ hai và tránh dùng Open UI. Kiểm tra đúng máy đích trước khi dán khóa quản trị.

- Sao chép URL công khai, Model ID và khóa Internet cho ứng dụng khách. Chỉ dùng **Copy admin key** cho giao diện Basalt nội bộ. Danh sách model cập nhật mỗi 10 giây. Trạng thái tunnel dựa trên phiên kết nối đã xác minh.
- **Keep this Internet key across restarts** mặc định tắt. Khi bật, khóa Internet hiện tại được lưu dạng văn bản thuần tại `~/.basalt-share/<installation-id>/internet.key` trong hồ sơ người dùng trên máy chủ. Hãy bảo vệ thư mục này. **Rotate Internet key** và phím **R** cập nhật cả bản đã lưu. Bỏ chọn để xóa bản đã lưu, khóa hiện tại vẫn dùng được đến hết phiên. URL Quick Tunnel vẫn thay đổi mỗi lần chạy.
- `BASALT_SHARE_KEY` được ưu tiên và vô hiệu hóa quản lý khóa trên panel. Bỏ biến này để dùng lại thiết lập đã lưu. **Stop sharing** đóng panel, tunnel và server do Export URL khởi động.
- Panel dùng gateway của Local Kit và `/v1/models` có xác thực, giữ nguyên mã nguồn và cơ chế cập nhật Basalt. Bảng GPU phía trên vẫn áp dụng. Bộ cài Ubuntu chưa có cấu hình RTX 40. Nếu cổng 18089 bận, các phím tắt terminal vẫn hoạt động.

### Thiết lập Named Tunnel

1. Trong bảng điều khiển Cloudflare, tạo **một tunnel riêng** dùng trình kết nối cloudflared. Chỉ dùng tunnel do bạn quản lý vì cấu hình từ xa quyết định dịch vụ nội bộ nào Cloudflare có thể truy cập.
2. Thêm tuyến **Published application**, ví dụ `ai.example.com`. Chọn **HTTP** rồi nhập `127.0.0.1:18088` vào ô dịch vụ. Để trống đường dẫn. **Tuyệt đối không trỏ tới cổng 8080 của Basalt** vì sẽ bỏ qua gateway và làm lộ giao diện quản trị.
3. Chỉ sao chép token của tunnel trong lệnh thiết lập do Cloudflare cung cấp. Bộ công cụ sẽ tự chạy cloudflared. Trên Windows chọn mục 2, nhập tên miền không kèm giao thức hoặc đường dẫn, rồi dán token vào ô nhập ẩn. Giữ token trên máy chủ.
4. Đợi dòng **Base URL**. Script gửi yêu cầu không kèm khóa và kiểm tra mã nhận diện riêng trong phản hồi để xác nhận đúng gateway. Chuyển hướng, trang đăng nhập Cloudflare Access và thử thách trình duyệt sẽ chặn bước kiểm tra này.

### Kết nối và dừng chia sẻ

Trong cả Quick và Named, nhấn **Enter** để sao chép khóa Internet. Với các phím khác, gõ chữ rồi nhấn Enter. **A** sao chép khóa quản trị nội bộ mà không hiện khóa trên màn hình. **L** liệt kê địa chỉ Basalt UI trên máy và các địa chỉ LAN có thể dùng. Chỉ dùng khóa quản trị với Basalt UI nội bộ của bạn. **C** sao chép URL công khai. **K** hiện khóa Internet. **R** chỉ đổi khóa Internet. **S** dừng chia sẻ. Ubuntu cần phiên đồ họa có `wl-copy` hoặc `xclip` để sao chép vào clipboard. Bạn cũng có thể dùng `Stop-Export.bat` hoặc `bash stop_export.sh` trong cùng thư mục cài.

**SSH từ Windows Terminal.** Kết nối SSH trực tiếp, ngoài tmux hoặc screen. Chạy `bash export_url.sh clipboard-check` rồi dán vào Notepad. Nếu thấy `Basalt-clipboard-test`, chạy `bash export_url.sh`. Nhấn **Enter** để sao chép khóa Internet, **A** rồi Enter để sao chép khóa quản trị, **C** rồi Enter để sao chép URL. Các phím này gửi OSC 52 tới terminal trên Windows, không cần công cụ đồ họa Ubuntu. Khi khởi động qua SSH, khóa Internet được ẩn. Chỉ dùng terminal tin cậy và tắt ghi log phiên. OSC 52 không xác nhận kết quả nên hãy thử bằng chuỗi mẫu trước khi dùng khóa thật.

**Ubuntu Desktop.** Bộ cài Ubuntu thử cài công cụ clipboard phù hợp với phiên đồ họa. Nếu đã cài Basalt, chạy `sudo apt install wl-clipboard xclip` trong cửa sổ khác rồi thử lại **A**. X11 cũng hỗ trợ `xsel`. Phiên SSH không có giao diện đồ họa không truy cập được clipboard của desktop. Chạy `bash export_url.sh clipboard-check` để ghi đè clipboard bằng chuỗi mẫu `Basalt-clipboard-test` và kiểm tra phiên đồ họa. Lệnh này không đọc cấu hình Basalt hay mở tunnel.

Trong ứng dụng tương thích OpenAI, nhập Base URL hiển thị, gồm cả `/v1`. Dùng **khóa Internet** làm API key. Giữ kín khóa Basalt nội bộ và token Cloudflare. Gọi `GET /v1/models` để lấy tên model. Khi dùng `ask` từ xa, đặt `ASK_URL` thành địa chỉ đầy đủ kết thúc bằng `/v1/chat/completions` và `ASK_KEY` thành khóa Internet. Cả hai script tự tắt streaming cho Quick Tunnel. Có thể đặt `ASK_STREAM=0` để dùng JSON ở địa chỉ khác.

- Có thể chạy trực tiếp `Export-URL.bat quick`, `Export-URL.bat named --hostname ai.example.com`, `bash export_url.sh quick` hoặc `bash export_url.sh named --hostname ai.example.com`. Thay `quick` bằng `status` để xem trạng thái hoặc `stop` để dừng.
- Theo mặc định, mỗi lần khởi động tạo một khóa Internet ngẫu nhiên. Khi tự động hóa, cung cấp `BASALT_SHARE_KEY` (32–128 ký tự ngẫu nhiên gồm chữ và số ASCII hoặc `_.~-`). Named cần thêm `BASALT_SHARE_HOST` và `TUNNEL_TOKEN`. Nên lấy thông tin bí mật từ trình quản lý khóa. Đổi khóa trong terminal không sửa biến môi trường.
- Script đọc cổng và khóa nội bộ từ bản cài. Nếu dùng cấu hình riêng, đặt `BASALT_LOCAL_PORT` và `BASALT_LOCAL_KEY`. Basalt phải từ chối yêu cầu thiếu khóa. Mỗi máy chỉ chạy một gateway tại `127.0.0.1:18088` cùng lúc.
- Chỉ chuyển tiếp `GET /v1/models` và các yêu cầu JSON `POST` tới `/v1/chat/completions`, `/v1/messages`, `/v1/responses`. Dùng `Authorization: Bearer <khóa-internet>` hoặc `x-api-key`. Gateway chặn trang quản trị, log và các đường dẫn khác. Nếu server bật Vision, gửi ảnh dạng base64 trực tiếp. Giới hạn 16 MiB mỗi yêu cầu, tối đa hai yêu cầu đồng thời và 60 yêu cầu mỗi phút cho toàn gateway.
- Cloudflare giải mã HTTPS tại hạ tầng của họ. Chỉ chia sẻ với người tin cậy. Cấu hình truy cập LAN hiện tại giữ nguyên. Gateway gửi tín hiệu giữ kết nối [SSE](https://developers.cloudflare.com/tunnel/troubleshooting/) khi xử lý prompt dài. Yêu cầu không dùng streaming vẫn có thể gặp [HTTP 524](https://developers.cloudflare.com/support/troubleshooting/http-status-codes/cloudflare-5xx-errors/error-524/).

<a id="update"></a>
## Auto Update

Mỗi lần khởi động, launcher Windows và Ubuntu kiểm tra bản x64 ổn định mới nhất trên GitHub Releases theo GPU đầu tiên trong `nvidia-smi`. Yêu cầu tới GitHub có thời gian chờ 5 giây. Nếu có bản mới, nhập **Y** hoặc **Yes** để tải, xác minh và cài trước khi mở server. Nhấn **Enter** hoặc **N** để giữ bản hiện tại. Nếu mất mạng hoặc chạy không có terminal tương tác, server vẫn khởi động và bỏ qua cập nhật. Nếu đã đồng ý cập nhật nhưng gặp lỗi, hãy xem thông báo trước khi khởi động lại.

Để bỏ qua kiểm tra lúc khởi động, đặt `$env:BASALT_CHECK_UPDATES = "0"` trong PowerShell trước khi chạy file BAT hoặc chạy `BASALT_CHECK_UPDATES=0 bash ./start_qwen4.sh`. Bạn vẫn có thể cập nhật thủ công.

Máy đã cài cần launcher mới và `basalt_update.py`. Với Ubuntu cài ở vị trí mặc định, chạy `bash ubuntu/start_qwen4.sh` từ repo đã cập nhật. Với Windows, sao lưu launcher và chạy lại bộ cài với đường dẫn, API key và cổng cũ rồi dùng `Start-Qwen4.bat` vừa tạo. Launcher tùy chỉnh và lệnh gọi trực tiếp engine không tự có tính năng này.

**1. Kiểm tra khi server vẫn đang chạy.** Từ thư mục gốc repo, chạy lệnh theo hệ điều hành. Máy đã cài Basalt không cần cài lại.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\windows\Update-Basalt-Windows.ps1 -CheckOnly
```

```bash
bash ./update_basalt_ubuntu.sh --check-only
```

**2. Cập nhật.** Dừng Basalt bằng Ctrl+C trong terminal chạy server. Chạy một trong hai lệnh sau, rồi mở lại bằng launcher thường dùng và gửi câu hỏi thử. Không khởi động server khi công cụ đang thay file.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\windows\Update-Basalt-Windows.ps1
```

```bash
bash ./update_basalt_ubuntu.sh
```

**3. Quay lại bản trước nếu cần.** Dừng Basalt trước. Các lệnh sau khôi phục bản cài đã sao lưu gần nhất mà không cần kết nối GitHub. Cũng dùng cách này nếu quá trình thay file bị ngắt giữa chừng.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\windows\Update-Basalt-Windows.ps1 -Rollback
```

```bash
bash ./update_basalt_ubuntu.sh --rollback
```

### Phạm vi cập nhật

- Công cụ so sánh phiên bản và SHA-256. Nếu nhận diện được máy đang dùng đúng bản mới nhất, công cụ bỏ qua tải gói. Bản cũ chưa có thông tin nhận diện có thể cần tải gói để đối chiếu. Nếu thiếu hoặc sai SHA-256, công cụ dừng cập nhật.
- Công cụ chuẩn bị engine, server, công cụ, dữ liệu và tài liệu trong thư mục tạm, cài thư viện Python riêng cho bản mới và kiểm tra phiên bản cùng các cờ trong launcher qua phần trợ giúp. Nếu kiểm tra sau cập nhật thất bại, công cụ tự khôi phục bản cũ. Các kiểm tra này không chạy suy luận.
- Model, API key, launcher, context, Conda và môi trường ảo Ubuntu được giữ nguyên. Bản sao lưu trong `.basalt-updates/` chiếm dung lượng ổ đĩa. Lệnh rollback chỉ dùng bản sao lưu gần nhất. Giữ bản sao này đến khi đã kiểm thử bản mới.
- Trên Linux, dùng Ubuntu 24.04 x86-64 với CUDA Runtime 13 và cuBLAS do bộ cài cung cấp. Binary Ampere v0.7.2-ampere.1 cần glibc 2.38 trở lên. Nếu gặp lỗi thiếu thư viện, hãy kiểm tra môi trường trước khi cập nhật lại.
- Cần Python 3.12 trở lên và curl. Windows tìm Python theo tên môi trường Conda trong launcher và hỗ trợ launcher cũ có lưu đường dẫn Python. Có thể chỉ định `-CondaEnvName` hoặc `-PythonPath`. Ubuntu ưu tiên `.venv` của bản cài. Khi chạy từ repo, giữ `basalt_update.py` ở thư mục gốc. Bản cài mới từ repo đầy đủ có sẵn bản sao trình cập nhật.

## API

Mở [Basalt UI](http://localhost:8080/), nhập giá trị khóa rồi bấm **Connect**. Chỉ dán giá trị, bỏ tiền tố `Bearer` và phần khai báo biến. Khi đổi cổng, nhớ cập nhật URL.

| Mục | Giá trị mặc định |
|---|---|
| OpenAI Base URL | `http://localhost:8080/v1` |
| Chat Completions | `POST /v1/chat/completions` |
| Model ID và context | `GET /v1/models` |
| Anthropic Base URL | `http://localhost:8080` |
| Anthropic Messages | `POST /v1/messages` |

- **Windows** — `ask.bat` đọc khóa và cổng từ `Start-Qwen4.bat` hoặc `run_qwen.bat` cùng thư mục.
- **Ubuntu** — `ask.sh` và server dùng chung `./.basalt-config`. Khởi động lại server sau khi sửa `MY_API_KEY` hoặc `PORT`.
- **LAN** — Thay `localhost` bằng IP của server. Khi dùng `ask` từ máy khác, đặt `ASK_URL` thành URL đầy đủ của Chat Completions và đặt `ASK_KEY` trong cùng terminal. Dùng mạng riêng đáng tin cậy vì HTTP không mã hóa khóa hoặc hội thoại.

Ví dụ cho Claude Code trong Bash khi đã đặt `ASK_KEY`. Thay `SERVER_IP` bằng địa chỉ thật.

```bash
export ANTHROPIC_BASE_URL="http://SERVER_IP:8080"
export ANTHROPIC_AUTH_TOKEN="$ASK_KEY"
claude
```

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
| `401`, `403` | Đối chiếu khóa của client với `MY_API_KEY` trên đúng server. Kiểm tra xem `ASK_KEY` có đang ghi đè khóa không. |
| Không thấy model | Kiểm tra thư mục `models`. Nếu chỉ có file `.part`, chạy lệnh tải tiếp. |
| Hết VRAM | Giảm `MAX_CONTEXT` trong launcher Windows hoặc chạy `MAX_CONTEXT=16384 bash ./start_qwen4.sh`. Trên RTX 30, chọn pack tương thích Ampere. |
| `k8v4` báo lỗi streaming | Bỏ `--kv-resident` khỏi launcher cũ. |
| Thiếu DLL CUDA hoặc module Python | Kiểm tra driver, phiên bản Python và môi trường đã cài. Chạy lại bộ cài với khóa cũ để bổ sung phụ thuộc. |
| `Bad substitution` | Chạy script bằng Bash. |
| Lỗi dấu tiếng Việt trong PowerShell | Dùng `ask.bat` để gửi nội dung UTF-8. |
| Đọc model chậm | Đặt model trên SSD NVMe. Nếu đủ RAM, thử `PLE_IO=ram`. |

## Kiểm thử

Các bài thử trong [tests/](tests/) kiểm tra lựa chọn GPU, tải tiếp và xác minh model bằng dữ liệu mô phỏng. Chúng không đo tốc độ sinh token trên GPU thật.
