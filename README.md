# Susumu Desktop (Windows)

Ứng dụng học tiếng Nhật **Susumu** cho Windows — đóng gói thành 1 file cài đặt chuẩn **`Susumu-Setup.exe`** (Inno Setup), bấm *Next → Install* như mọi phần mềm Windows khác.

## Cài đặt & Sử dụng

1. Vào mục **[Releases](https://github.com/tungtt2012/susumu-desktop/releases/latest)** và tải **`Susumu-Setup.exe`** (~238.1 MB).
2. Chạy **`Susumu-Setup.exe`** (nếu Windows SmartScreen hiện cảnh báo do file chưa mua chứng thư ký số, bấm **More info → Run anyway**).
3. Trình cài đặt sẽ cài Susumu vào `%LOCALAPPDATA%\Programs\Susumu\`, tạo biểu tượng trên **Desktop**, **Start Menu** và mục gỡ cài đặt trong **Windows Settings → Apps**.

## Tính năng nổi bật

- **Tự tải audio sau khi cài**:
  - Bộ cài chỉ gồm giao diện, dữ liệu sách/đề thi và ảnh đề.
  - Khi mở app, Susumu tự động tải 7 gói audio từ Google Drive (`tts`, `minna`, `shinkanzen`, `marugoto`, `official`, `nook`, `topic_listening`) về `%LOCALAPPDATA%\Susumu\audio\` kèm kiểm tra mã SHA-256.
- **Thông báo góc phải dưới màn hình không cướp focus**:
  - Hiển thị popup ở **4 góc màn hình** (chọn trong Cài đặt: dưới phải / trên phải / dưới trái / trên trái) theo lịch **Nhắc học định kỳ**, đồng bộ theo 8 theme của Susumu (Kem giấy, Anh đào, Matcha, Sumi…).
  - **Với Kanji**: hiển thị chữ Kanji lớn kèm **hoạt ảnh nét viết SVG có đánh số thứ tự nét**, âm Hán Việt, On/Kun, nghĩa đầy đủ và **toàn bộ danh sách ví dụ** (bấm loa nghe trực tiếp từng từ).
  - Tương tác ngay trên thẻ thông báo: `✓ Đã thuộc`, `★ Khó nhớ`, `🔊 Nghe`, `Xem chi tiết`, `→ Tiếp`.
- **Chạy ngầm ở khay hệ thống (System Tray)**:
  - Bấm `×` trên cửa sổ chính sẽ thu nhỏ xuống khay hệ thống để tiếp tục nhắc học đúng giờ.
  - Chuột phải biểu tượng khay hệ thống để: **Mở Susumu**, **Gửi thông báo ngay**, bật/tắt **Khởi động cùng Windows**, hoặc **Thoát hẳn**.

## Tự build từ mã nguồn

Yêu cầu Python 3.11+, Inno Setup 6 (`ISCC.exe`) và thư mục `tools/study_app/{web,data,official_media}` từ repo gốc:

```powershell
pip install -r desktop/requirements.txt
python -X utf8 desktop/build_windows.py
```

Kết quả build nằm tại `build/susumu_windows/Susumu-Setup.exe`.
