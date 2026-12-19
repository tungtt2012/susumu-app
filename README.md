# Susumu Desktop (Windows)

Ứng dụng học tiếng Nhật **Susumu** phiên bản độc lập cho Windows (`Susumu.exe`), đóng gói bằng Python (`pywebview` + Edge WebView2 + `pystray`).

## Tải về & Sử dụng ngay

1. Vào mục **[Releases](https://github.com/tungtt2012/susumu-desktop/releases/latest)** và tải **`Susumu-Windows.zip`** (~246.6 MB).
2. Giải nén thư mục `Susumu` ra bất kỳ đâu trên máy tính (yêu cầu Windows 10/11 có sẵn Microsoft Edge WebView2).
3. Chạy **`Susumu.exe`**.

## Tính năng nổi bật

- **Đóng gói độc lập, tự tải audio sau khi mở**:
  - Gói tải về chỉ gồm giao diện, dữ liệu sách/đề thi và ảnh đề (~90–250 MB).
  - Sau khi mở app lần đầu, Susumu tự động tải 7 gói audio từ Google Drive (`tts`, `minna`, `shinkanzen`, `marugoto`, `official`, `nook`, `topic_listening`) về `%LOCALAPPDATA%\Susumu\audio\` kèm kiểm tra mã SHA-256.
- **Thông báo góc màn hình không cướp focus**:
  - Hiển thị popup góc phải dưới màn hình theo lịch **Nhắc học định kỳ**, đồng bộ theo 8 theme của Susumu (Kem giấy, Anh đào, Matcha, Sumi…).
  - **Với Kanji**: hiển thị chữ Kanji lớn kèm **hoạt ảnh nét viết SVG có đánh số thứ tự nét**, âm Hán Việt, On/Kun, nghĩa đầy đủ và **toàn bộ danh sách ví dụ** (bấm loa nghe trực tiếp từng từ).
  - Tương tác ngay trên thẻ thông báo: `✓ Đã thuộc`, `★ Khó nhớ`, `🔊 Nghe`, `Xem chi tiết`, `→ Tiếp`.
- **Chạy ngầm ở khay hệ thống (System Tray)**:
  - Bấm `×` trên cửa sổ chính sẽ thu nhỏ xuống khay hệ thống để tiếp tục nhắc học đúng giờ.
  - Chuột phải biểu tượng khay hệ thống để: **Mở Susumu**, **Gửi thông báo ngay**, bật/tắt **Khởi động cùng Windows**, hoặc **Thoát hẳn**.

## Tự build từ mã nguồn

Yêu cầu Python 3.11+ và thư mục `tools/study_app/{web,data,official_media}` từ repo gốc:

```powershell
pip install -r desktop/requirements.txt
python -X utf8 desktop/build_windows.py
```

Kết quả build nằm tại `build/susumu_windows/dist/Susumu/Susumu.exe` và `build/susumu_windows/Susumu-Windows.zip`.
