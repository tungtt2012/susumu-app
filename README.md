# Susumu Desktop (Windows)

Ứng dụng học tiếng Nhật **Susumu** dành cho Windows — cài đặt trực tiếp vào Start Menu & Desktop, chạy qua `pythonw.exe` có chữ ký số chính thức (tương thích Windows 11 Smart App Control).

## Cài đặt & Sử dụng

1. Vào mục **[Releases](https://github.com/tungtt2012/susumu-desktop/releases/latest)** và tải **`Susumu-Windows-Installer.zip`** (~203.1 MB).
2. Giải nén file `.zip`, mở thư mục `Susumu-Installer` và chạy **`Install-Susumu.cmd`**.
3. Bộ cài sẽ tự động:
   - Kiểm tra Python 3.10+ (tự cài bản chính thức nếu máy chưa có).
   - Cài Susumu vào `%LOCALAPPDATA%\Programs\Susumu\`.
   - Tạo shortcut **Susumu** trên **Desktop** và **Start Menu**, đăng ký mục gỡ cài đặt trong **Windows Settings → Apps**.
   - Tự mở app ngay sau khi cài xong.

## Tính năng nổi bật

- **Tự tải audio sau khi cài**:
  - Bộ cài chỉ gồm giao diện, dữ liệu sách/đề thi và ảnh đề.
  - Khi mở app, Susumu tự động tải 7 gói audio từ Google Drive (`tts`, `minna`, `shinkanzen`, `marugoto`, `official`, `nook`, `topic_listening`) về `%LOCALAPPDATA%\Susumu\audio\` kèm kiểm tra mã SHA-256.
- **Thông báo góc phải dưới màn hình không cướp focus**:
  - Hiển thị popup góc phải dưới theo lịch **Nhắc học định kỳ**, đồng bộ theo 8 theme của Susumu (Kem giấy, Anh đào, Matcha, Sumi…).
  - **Với Kanji**: hiển thị chữ Kanji lớn kèm **hoạt ảnh nét viết SVG có đánh số thứ tự nét**, âm Hán Việt, On/Kun, nghĩa đầy đủ và **toàn bộ danh sách ví dụ** (bấm loa nghe trực tiếp từng từ).
  - Tương tác ngay trên thẻ thông báo: `✓ Đã thuộc`, `★ Khó nhớ`, `🔊 Nghe`, `Xem chi tiết`, `→ Tiếp`.
- **Chạy ngầm ở khay hệ thống (System Tray)**:
  - Bấm `×` trên cửa sổ chính sẽ thu nhỏ xuống khay hệ thống để tiếp tục nhắc học đúng giờ.
  - Chuột phải biểu tượng khay hệ thống để: **Mở Susumu**, **Gửi thông báo ngay**, bật/tắt **Khởi động cùng Windows**, hoặc **Thoát hẳn**.

## Gỡ cài đặt

- Mở **Windows Settings → Apps → Installed apps → Susumu - Học tiếng Nhật → Uninstall** (hoặc chạy `Uninstall-Susumu.cmd` trong `%LOCALAPPDATA%\Programs\Susumu\`).
