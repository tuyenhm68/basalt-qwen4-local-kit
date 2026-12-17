# Basalt Qwen4-35B-A3B

**Tiếng Việt** · [English](README.md)

Bộ cài này chạy Qwen4-35B-A3B trên máy có GPU NVIDIA. Bộ cài chọn bản Basalt và model theo GPU đầu tiên mà `nvidia-smi` liệt kê, sau đó tạo lệnh khởi động theo dung lượng VRAM.

| Hệ điều hành | Cài lần đầu | Khởi động server | Thử trong cửa sổ thứ hai |
|---|---|---|---|
| Windows | Nhấp đúp `install.bat` | Nhấp đúp `start.bat` | `windows\ask.bat "Xin chao"` (CMD) |
| Ubuntu | `bash install.sh` | `bash start.sh` | `bash ubuntu/ask.sh "Xin chao"` |

Chạy các lệnh trên từ thư mục gốc repo. Giữ cửa sổ server mở. Đợi model nạp xong rồi mở liên kết **Control Panel** riêng trong cửa sổ đó để sao chép URL, khóa và Model ID. Nhấn `Ctrl+C` để dừng.

Dùng `http://127.0.0.1:8080/v1` trên cùng máy hoặc `http://IP_LAN:8080/v1` từ máy khác trong mạng. Cả hai dùng `MY_API_KEY`. Launcher không mở tunnel Internet. Basalt lắng nghe trên mọi giao diện mạng, vì vậy chỉ cho phép truy cập từ mạng tin cậy trong tường lửa.

## Trước khi cài

- Dùng Windows 10/11 x64 hoặc Ubuntu 24.04 x86-64 với driver NVIDIA R580 trở lên cho CUDA 13. Chạy `nvidia-smi` để kiểm tra.
- Dành ít nhất 38 GiB trống cho model và thêm dung lượng cho môi trường Python, thư viện CUDA và file tạm.

Clone repo hoặc giải nén toàn bộ file ZIP. Theo mặc định, bộ cài đặt Basalt ngay trong thư mục này và lưu model vào `models/`. Giữ lại thư mục sau khi cài.

```sh
git clone https://github.com/tuyenhm68/basalt-qwen4-local-kit.git
cd basalt-qwen4-local-kit
```

| Hệ điều hành | GPU | Compute capability | Basalt | Model tự tải |
|---|---|---|---|---|
| Windows, Ubuntu | RTX 30 | 8.6 | [Ampere v0.7.2-ampere.1](https://github.com/dunkman/Basalt-Ampere/releases/tag/v0.7.2-ampere.1) | [Heretic Q4_K_S-MTP](https://huggingface.co/ristiisa/Qwen4-35B-A3B-Heretic-Q4_K_S-Basalt-Ampere) · 37.7 GB |
| Windows | RTX 40 | 8.9 | [Ada v0.7.3-ada.5](https://github.com/KurrynDev13/Basalt-Ada/releases/tag/v0.7.3-ada.5) | [NVFP4](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) · 34.4 GB |
| Windows, Ubuntu | RTX 50 | 12.0 | [Basalt v0.7.3](https://github.com/jesdga95/basalt/releases/tag/v0.7.3) | [NVFP4](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) · 34.4 GB |

## Windows

`install.bat` tự cài Visual C++ Redistributable và Miniconda nếu thiếu, chuẩn bị môi trường Conda `basalt` với Python 3.12 và tải model. Windows có thể yêu cầu quyền quản trị để cài Visual C++. Nếu phải khởi động lại máy, chạy lại bộ cài sau đó. Bạn có thể mở `start.bat` mà không cần kích hoạt Conda.

Bộ cài tạo khóa API ngẫu nhiên cho bản cài mới và dùng lại khóa hiện có khi cài lại. Bạn có thể xem `MY_API_KEY` trong `kit/Start-Qwen4.bat`. Hãy giữ bí mật khóa này.

Có thể thêm tùy chọn trong CMD, ví dụ `install.bat -CheckOnly`. Dùng `-SkipCondaInit` để bỏ qua bước khởi tạo Conda cho shell.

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

Chạy `bash install.sh` bằng tài khoản thông thường. Bộ cài dùng APT để cài các gói còn thiếu và có thể yêu cầu mật khẩu `sudo`. Script tạo môi trường `.venv/` với Python 3.12 trở lên, kiểm tra thư viện CUDA và tải model. Sau đó chạy `bash start.sh`.

Bộ cài lưu khóa API và cấu hình vào `.basalt-config` với quyền `600`. Giữ bí mật file này. Khi cài, có thể đặt `API_KEY` hoặc `PORT` để ghi đè cấu hình đã lưu.

- Chỉ kiểm tra máy: `bash install.sh --check`.
- Cài vào thư mục khác: `bash install.sh "/mnt/ssd/Basalt"`. Chạy các script trong thư mục đã chọn.
- Dùng model có sẵn: `SKIP_MODEL_DOWNLOAD=1 bash install.sh` rồi đặt tệp `.basalt` vào `./models/`.

Nếu đã cài ở `~/basalt`, chạy `bash install.sh ~/basalt` để tiếp tục dùng thư mục đó. Lệnh cài mặc định không di chuyển dữ liệu cũ.

## Tải tiếp model

Cả hai bộ cài thử tối đa 5 lần. Giữ file `.part` và chạy lệnh tương ứng bên dưới từ repo với đúng thư mục cài ban đầu. File chỉ được đổi sang `.basalt` sau khi khớp kích thước và SHA-256. Nếu thư mục `models` đã có file `.basalt` khác rỗng, bộ cài bỏ qua tải và không xác minh lại file đó.

Windows (CMD) — `install.bat -ModelOnly`. Ubuntu — `bash install.sh`. Nếu cài ở thư mục khác, hãy chỉ định lại đúng thư mục đó.

## Control Panel nội bộ

Khi chạy `start.bat` hoặc `bash start.sh`, mở **đường dẫn riêng** ở dòng `Control Panel (rieng tu)` trong terminal. Sao chép cả phần sau dấu `#`. Đường dẫn này cho phép lấy API key, vì vậy đừng chia sẻ hoặc chụp màn hình dòng này. F5 giữ phiên trong cùng tab. Khi khởi động lại server, mở liên kết mới.

- Dùng **Copy URL** trên máy chủ hoặc **Copy LAN URL** cho máy khác trong mạng. Khi chọn IP LAN, liên kết **Basalt UI · LAN** cũng đổi theo.
- Bấm **Copy key** để lấy API key của Basalt. Khi danh sách model hiện ra, chọn model rồi bấm **Copy ID**.
- Trong **Basalt Admin**, bấm **Open Basalt UI** để tự đăng nhập trong tab mới. Nếu trình duyệt chặn cửa sổ bật lên, hãy cho phép trang Control Panel mở tab. Tab quản trị dùng mã phiên tạm, proxy nội bộ gắn Admin key khi gọi Basalt. Khi mở trực tiếp qua cổng 8080 hoặc LAN, bấm **Copy Admin key**, dán vào **API KEY** rồi bấm **Connect**.
- Panel chỉ lắng nghe tại `127.0.0.1:8089`. Nếu cổng này bận, Basalt vẫn chạy.

Nếu dùng Windows để SSH vào Ubuntu, kết nối bằng `ssh -L 8089:127.0.0.1:8089 user@IP_UBUNTU`, chạy `bash start.sh` rồi mở liên kết riêng trên Windows. Chỉ cần chuyển tiếp cổng 8089 để dùng Control Panel và **Open Basalt UI**. Dùng IP LAN của Ubuntu cho API trên Windows.

## API

Mở [Basalt UI](http://localhost:8080/), nhập giá trị khóa rồi bấm **Connect**. Chỉ dán giá trị, bỏ tiền tố `Bearer` và phần khai báo biến. Khi đổi cổng, nhớ cập nhật URL.

| Mục | Giá trị mặc định |
|---|---|
| OpenAI Base URL | `http://localhost:8080/v1` |
| Chat Completions | `POST /v1/chat/completions` |
| Danh sách model | `GET /v1/models` |
| Anthropic Base URL | `http://localhost:8080` |
| Anthropic Messages | `POST /v1/messages` |

Các script `ask` tự đọc cấu hình cục bộ. Khi gọi server khác, đặt `ASK_URL` thành URL đầy đủ kết thúc bằng `/v1/chat/completions` và `ASK_KEY` thành khóa của server đó.

## Sao chép qua SSH trên Ubuntu

Kết nối SSH trực tiếp từ Windows Terminal. Dùng phím tắt trong cửa sổ đang chạy `bash start.sh` hoặc mở phiên SSH thứ hai tại cùng thư mục để chạy lệnh độc lập. Các lệnh này không khởi động thêm server và không cần chuyển tiếp cổng.

| Nội dung | Phím tắt | Lệnh độc lập |
|---|---|---|
| API key | Enter | `bash start.sh key` |
| URL API mạng LAN | C rồi Enter | `bash start.sh url` |
| Model ID đầu tiên | M rồi Enter | `bash start.sh model` |

Đợi Basalt sẵn sàng trước khi lấy Model ID. Lệnh độc lập đọc cấu hình hiện tại. Nếu bạn đặt biến môi trường riêng khi khởi động, hãy dùng phím tắt trong phiên đó.

OSC 52 gửi dữ liệu tới clipboard của máy đang mở SSH. Kiểm tra bằng cách dán vì terminal không xác nhận kết quả. Dùng SSH tương tác có TTY, ngoài tmux và screen. Tránh ghi log phiên vì dữ liệu OSC 52 có thể được giải mã. **K rồi Enter** hiển thị khóa trực tiếp trên màn hình.

## Context mặc định theo VRAM

| VRAM (MiB) | Windows RTX 30/40 | Windows RTX 50 | Ubuntu RTX 30/50 |
|---|---:|---:|---:|
| < 7500 | 8192 | 8192 | 8192 |
| 7500–10999 | 16384 | 32768 | 32768 |
| 11000–14999 | 32768 | 32768 | 65536 |
| 15000–21999 | 65536 | 65536 | 65536 |
| ≥ 22000 | 204800 | 204800 | 204800 |

Các mức trên là số token khởi điểm cho một GPU. Máy dưới 8 GB VRAM có thể không nạp được model. Bộ cài chọn `--ple-io direct` khi hệ điều hành báo dưới 46 GiB RAM và `ram` từ ngưỡng đó. Khi đổi kiến trúc GPU, nên cài sang thư mục khác để tránh dùng nhầm binary cũ.

Đặt context window của ứng dụng khách theo giá trị `ctx=` trong log server. Ví dụ, RTX 5050 8 GB mặc định dùng **32768** token. Giới hạn này bao gồm câu hỏi, lịch sử, dữ liệu công cụ và câu trả lời. Nếu riêng đầu vào đã vượt giới hạn, hãy tóm tắt hội thoại hoặc mở phiên mới.

## Cập nhật bộ script

Dừng server rồi chạy `git pull` trong thư mục đã clone để cập nhật bộ script. Nếu cần tạo lại các script khởi động trong thư mục cài đặt, hãy sao lưu tùy chỉnh và chạy lại bộ cài với đường dẫn và cổng cũ.

**Ubuntu** — Script giữ khóa hợp lệ và tự tạo khóa mới nếu thiếu, trống hoặc còn giá trị mẫu. Khi có thông báo tạo khóa mới, dùng **Copy key** trong Control Panel để cập nhật ứng dụng khách.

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
