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
| Windows, Ubuntu | RTX 40 | 8.9 | [Ada v0.7.3-ada.5](https://github.com/KurrynDev13/Basalt-Ada/releases/tag/v0.7.3-ada.5) | [NVFP4](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) · 34.4 GB |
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

| VRAM (MiB) | Windows & Ubuntu · RTX 30/40/50 |
|---|---:|
| < 7500 | 8192 |
| 7500–10999 | 32768 |
| 11000–21999 | 65536 |
| ≥ 22000 | 204800 |

Các mức trên là số token khởi điểm cho một GPU. Máy dưới 8 GB VRAM có thể không nạp được model. Bộ cài chọn `--ple-io direct` khi hệ điều hành báo dưới 46 GiB RAM và `ram` từ ngưỡng đó. Khi đổi kiến trúc GPU, nên cài sang thư mục khác để tránh dùng nhầm binary cũ.

Đặt context window của ứng dụng khách theo giá trị `ctx=` trong log server. Giới hạn này bao gồm câu hỏi, lịch sử, dữ liệu công cụ và câu trả lời. Nếu riêng đầu vào đã vượt giới hạn, hãy tóm tắt hội thoại hoặc mở phiên mới.

### Tự động giới hạn token suy luận và đầu ra

Trên Windows và Ubuntu, bộ kit kiểm tra `--help` của server đã cài và tự bật từng tùy chọn được hỗ trợ khi khởi động, kể cả khi dùng Auto Tune hoặc sau lệnh `reset`. Bạn không cần nhập thêm tham số. Console hiển thị **Reasoning Budget** và **Fit Max Tokens**. Tùy chọn hiện `unavailable` sẽ được bỏ qua.

Giá trị mặc định của `--reasoning-budget-tokens` là `min(context // 8, 8192)`, tính theo context thực tế của lần chạy. Ví dụ, 8K, 16K và 32K tương ứng với 1.024, 2.048 và 4.096 token suy luận. Từ 64K trở lên (kể cả 200K và 512K), ngân sách là 8.192 token.

Đặt `max_tokens` của ứng dụng khách cao hơn ngân sách suy luận để dành chỗ cho câu trả lời. Ví dụ, với ngân sách 8.192 token, có thể thử giới hạn đầu ra 16.384 token nếu context còn đủ chỗ. Nếu ứng dụng gửi `reasoning_budget_tokens` trong yêu cầu, server ưu tiên giá trị đó.

`--fit-max-tokens` giảm giới hạn đầu ra khi phần context còn lại ít hơn mức yêu cầu. Tùy chọn này không tóm tắt lịch sử hội thoại. Nếu riêng đầu vào đã chiếm hết context, hãy dùng chức năng compact của ứng dụng khách hoặc mở hội thoại mới.

### Chọn context khi khởi động trên Windows và Ubuntu

Tham số dòng lệnh được ưu tiên trước `MAX_CONTEXT`, sau đó mới đến cấu hình đã lưu. Nhập số token nguyên từ 8192 đến 1048576 hoặc dùng hậu tố K và M (1K = 1024, 1M = 1048576). Ví dụ, `512K` tương đương `524288`. Các lệnh dưới đây giữ nguyên cấu hình đã lưu.

| Môi trường | Thử một lần | Dùng biến môi trường | Xóa biến trong phiên hiện tại |
|---|---|---|---|
| CMD | `start.bat 512K` | `set MAX_CONTEXT=524288` rồi chạy `start.bat` | `set MAX_CONTEXT=` |
| PowerShell | `.\start.bat 512K` | `$env:MAX_CONTEXT='512K'` rồi chạy `.\start.bat` | `Remove-Item Env:MAX_CONTEXT` |
| Ubuntu | `bash start.sh 512K` | `MAX_CONTEXT=524288 bash start.sh` | Chỉ áp dụng cho lệnh đó. Nếu đã dùng `export`, chạy `unset MAX_CONTEXT`. |

**Nếu đã cài ngay trong repo đã clone**, hãy dừng Basalt rồi chạy hai lệnh sau trong PowerShell tại thư mục gốc của repo. Bạn có thể bỏ qua bước cài lại.

```powershell
git pull
.\start.bat 512K
```

Ở lần chạy đầu tiên, Windows sao lưu launcher cũ đang dùng thành `*.bat.<id>.bak` bên cạnh file gốc và chuyển giá trị `MAX_CONTEXT` cố định thành giá trị mặc định. Context đã lưu, API key, cổng và cấu hình Conda được giữ nguyên. Giữ kín bản sao lưu vì file này có thể chứa API key. Nếu đã cài ngoài repo, chạy lại bộ cài với đúng thư mục đích cũ để cập nhật bản sao đó.

Trên Ubuntu, chạy `bash start.sh 512K` sau khi kéo code trong thư mục cài đặt. Trên cả hai hệ điều hành, xóa biến môi trường và khởi động không kèm tham số để dùng cấu hình đã lưu.

### Thử giới hạn context trên GPU NVIDIA

Chạy `nvidia-smi` để xem tổng VRAM. Dựa vào giá trị `ctx=` trong log server để chọn mức thử tiếp theo, kể cả khi giá trị này khác mức mặc định của bộ cài. Quy trình này áp dụng chung cho các GPU NVIDIA được hỗ trợ.

- Đang dùng 32K thì thử 48K, sau đó 64K.
- Đang dùng 64K thì thử 96K, sau đó 128K.
- Đang dùng 128K thì thử 160K, sau đó 200K. Nếu đã ở 200K, hãy kiểm tra độ ổn định tại mức này trước.

Trước mỗi lần thử, dừng server bằng **Ctrl+C**. Chạy **một lệnh** trong thư mục cài đặt và kiểm tra độ ổn định trước khi tăng tiếp.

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

**Thử nghiệm trên 200K.** [Tài liệu Qwen4-35B-A3B NVFP4](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) công bố giới hạn 1.048.576 token. Hãy kiểm tra xem model và phiên bản engine đang dùng có hỗ trợ mức muốn thử hay không. Khi 200K đã ổn định, lần lượt thử 256K, 512K, 768K và 1M. Lặp lại các bước kiểm tra bên dưới ở từng mức. Ngay cả máy có 32 GB VRAM và 128 GB RAM cũng có thể thiếu bộ nhớ khi xử lý yêu cầu dài tới 1M token. Các lệnh thử giữ nguyên cấu hình mặc định của bộ cài.

1. Kiểm tra `ctx=` trong log server có đúng với mức vừa chọn. Chờ model tải xong rồi đặt cùng giới hạn trong ứng dụng khách.
2. Trên Windows, chạy `nvidia-smi -l 2` ở cửa sổ khác và theo dõi RAM trong Task Manager. Trên Ubuntu, chạy lệnh sau ở terminal thứ hai khi gửi yêu cầu.

   ```bash
   watch -n 2 'nvidia-smi --query-gpu=name,memory.used,memory.free,utilization.gpu --format=csv; free -h'
   ```

3. Thử lại cùng một hội thoại ở mỗi mức, sau đó tăng dần độ dài đầu vào đến gần giới hạn và chừa chỗ cho câu trả lời. Ví dụ, với đầu vào 46.684 token, mức 48K chỉ còn 2.468 token. Hãy thử 64K nếu cần dành 4.096 token cho câu trả lời.
4. So sánh tốc độ sinh token (`tg`) duy trì qua nhiều lượt với điều kiện cache tương đương. Chỉ dựa vào tốc độ đỉnh hoặc việc server khởi động thành công thì chưa đủ để đánh giá độ ổn định. Nếu hết bộ nhớ, máy dùng nhiều swap hoặc tốc độ giảm mạnh, hãy quay lại mức ổn định gần nhất.

## Tự động tối ưu trên Windows và Ubuntu

Sau khi cài đặt, chỉ cần chạy `start.bat` trên Windows hoặc `bash start.sh` trên Ubuntu. Nếu đã cài ngay trong repo, hãy dừng Basalt rồi chạy `git pull` trước. Bạn không cần xác nhận hay chạy thêm lệnh tối ưu.

1. Launcher dùng KV và drafter trong `.basalt-performance.json` nếu cấu hình khớp với GPU, model và engine.
2. Nếu chưa có cấu hình phù hợp, launcher tìm báo cáo JSON trong `benchmarks/` từ mới đến cũ. Báo cáo chưa chạy đủ 8 lượt vẫn dùng được. Chỉ các lượt thành công có trung vị tốc độ sinh token (TG) lớn hơn 0 mới được xếp hạng. Vì báo cáo cũ thiếu thông tin engine, bộ kit kiểm tra tên GPU, tên file model và bỏ qua báo cáo có trước thời điểm sửa file engine hoặc model.
3. Nếu không tìm thấy kết quả dùng được, bộ kit tự đo, lưu tổ hợp nhanh nhất rồi khởi động Basalt cùng Control Panel. Lần đầu có thể mất vài phút. Các lần sau dùng lại kết quả kể cả khi bạn đổi context.

Nếu không đo được tốc độ hợp lệ, launcher dùng cấu hình mặc định. Nếu chưa dừng được server tạm, quá trình khởi động sẽ dừng để tránh nạp thêm model. Context, API key và cổng được giữ nguyên.

### Đo lại hoặc tắt tự động tối ưu

Dừng Basalt, đóng các ứng dụng đang dùng nhiều GPU rồi chạy **một** lệnh trong thư mục cài đặt. Quá trình đo có thể mất nhiều phút vì mỗi cấu hình cần nạp lại model.

| CMD | PowerShell | Ubuntu |
|---|---|---|
| `start.bat benchmark` | `.\start.bat benchmark` | `bash start.sh benchmark` |

Benchmark dùng context đã lưu hoặc biến `MAX_CONTEXT`. Ví dụ trên Ubuntu, chạy `MAX_CONTEXT=128K bash start.sh benchmark`. Trên Windows, đặt biến môi trường theo hướng dẫn phía trên rồi chạy lệnh đo. Nếu có nhiều model, hãy kiểm tra tên file trên màn hình. Benchmark chọn file đầu tiên theo thứ tự tên.

Chương trình lần lượt thử **k8v4 và int8** với **auto, mtp, dflash2 và dmtp**. Ở chế độ auto, engine tự chọn nên có thể trùng với một cấu hình khác. Mỗi server tạm chỉ lắng nghe trên máy cục bộ với cổng và khóa ngẫu nhiên. Các cấu hình dùng cùng chế độ PLE, chạy từng yêu cầu một, gồm một lượt làm nóng và ba lượt đo (giải thích, viết code, xuất JSON). Mỗi câu trả lời khi đo có giới hạn 192 token.

Console hiển thị bước đang chạy, thời gian đã qua, phần trăm hoàn thành và thời gian còn lại ước tính. Nếu lượt làm nóng gặp HTTP 503, chương trình thử lại một lần. Cấu hình lỗi sẽ bị bỏ qua. Nếu chưa dừng được server tạm, benchmark lưu báo cáo một phần rồi dừng để tránh nạp thêm model. Nhấn Ctrl+C để hủy.

Nếu chủ động chạy lệnh `benchmark`, chương trình luôn đo lại, tự lưu cấu hình nhanh nhất rồi thoát. Chạy lệnh khởi động bình thường để phục vụ yêu cầu. Kiểm tra dòng `Benchmark settings` trên console.

Chạy `start.bat reset` hoặc `bash start.sh reset` để xóa lựa chọn đã lưu và giữ cấu hình mặc định. Lệnh này tắt tự động tối ưu và đọc lại báo cáo cho đến khi bạn chạy benchmark thủ công thành công. Các báo cáo vẫn được giữ lại.

| Cột | Ý nghĩa |
|---|---|
| PP / TG | Trung vị tốc độ đọc đầu vào và sinh câu trả lời do Basalt báo cáo, tính bằng token/giây |
| ACC | Trung vị tỷ lệ token dự đoán được chấp nhận |
| E2E | Trung vị số token đầu ra mỗi giây, tính cả thời gian xử lý đầu vào và gọi API nội bộ |
| VRAM / RAM | Mức sử dụng cao nhất lấy mẫu được trên GPU 0 và toàn hệ thống, tính bằng MiB, gồm cả ứng dụng khác |

Chương trình xếp hạng theo trung vị **TG** của các cấu hình hoàn thành và có đủ số liệu. Dấu gạch ngang biểu thị dữ liệu không có. Hãy so sánh trên cùng máy, cùng model và context. Các câu hỏi ngắn chưa đánh giá khả năng dùng hết context, chất lượng câu trả lời hay hiệu năng khi nhiều người dùng đồng thời.

Sau mỗi cấu hình, chương trình lưu số liệu từng lượt và lỗi vào `benchmarks/benchmark-YYYYMMDD-HHMMSS.json`. Nếu cài ngay trong repo, chỉ cần `git pull` để nhận script benchmark. Nếu cài ở thư mục riêng, dùng bộ cài để cập nhật bản sao đó.

## Cập nhật bộ script

**Cập nhật engine trên Windows.** Trong thư mục cài đặt, chạy `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Update-Basalt-Windows.ps1 -CheckOnly`. Để cập nhật, dừng Basalt và chạy lại lệnh trên sau khi bỏ `-CheckOnly`. Nếu script cũ báo thiếu `..\basalt_update.py`, hãy chạy `git pull` rồi chạy lại `install.bat` cho đúng thư mục cài đặt cũ. Bộ cài sao lưu script cũ trước khi thay thế. Trong repo đã clone, bạn cũng có thể chạy trực tiếp `.\windows\Update-Basalt-Windows.ps1`.

Dừng server rồi chạy `git pull` trong thư mục đã clone để cập nhật bộ script. Nếu cần tạo lại các script khởi động trong thư mục cài đặt, hãy sao lưu tùy chỉnh và chạy lại bộ cài với đường dẫn và cổng cũ.

Trên Ubuntu, chạy `bash ubuntu/update_basalt_ubuntu.sh --check-only` từ thư mục repo để kiểm tra phiên bản engine. Dừng Basalt rồi chạy `bash ubuntu/update_basalt_ubuntu.sh` để cập nhật. Nếu cài ở thư mục khác, thêm đường dẫn cài đặt ngay sau tên script. Trình cập nhật tự chọn Basalt-Ada cho RTX 40.

**Ubuntu** — Script giữ khóa hợp lệ và tự tạo khóa mới nếu thiếu, trống hoặc còn giá trị mẫu. Khi có thông báo tạo khóa mới, dùng **Copy key** trong Control Panel để cập nhật ứng dụng khách.

## Xử lý sự cố

| Triệu chứng | Cách xử lý |
|---|---|
| `401`, `403` | Đối chiếu khóa của client với `MY_API_KEY` trên đúng server. |
| Không thấy model | Kiểm tra thư mục `models`. Nếu chỉ có file `.part`, chạy lệnh tải tiếp. |
| Hết VRAM | Thử `.\start.bat 16K` hoặc `bash start.sh 16K`. Trên RTX 30, chọn pack tương thích Ampere. |
| `k8v4` báo lỗi streaming | Bỏ `--kv-resident` khỏi launcher cũ. |
| Thiếu DLL CUDA hoặc module Python | Kiểm tra driver, phiên bản Python và môi trường đã cài. Chạy lại bộ cài với khóa cũ để bổ sung phụ thuộc. |
| `Bad substitution` | Chạy script bằng Bash. |
| Đọc model chậm | Đặt model trên SSD NVMe. Nếu đủ RAM, thử `PLE_IO=ram`. |
