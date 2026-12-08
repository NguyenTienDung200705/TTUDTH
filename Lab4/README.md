# Kết nối và Mount Amazon S3 thành ổ đĩa mạng trên Windows

Dự án hướng dẫn thiết lập kho lưu trữ đám mây **Amazon S3**, phân quyền truy cập an toàn qua **AWS IAM**, và mount thư mục trên S3 thành ổ đĩa cục bộ (`S:`) trên Windows bằng **Rclone** và **WinFsp**.

## 1. Công cụ và Thông số sử dụng

- **AWS Region:** `ap-southeast-2` (Asia Pacific - Sydney)
- **S3 Bucket:** `han-s3-mount-bucket`
- **Thư mục đích:** `aws_folder/`
- **IAM User:** `rclone-s3-user` (quyền `AmazonS3FullAccess`)
- **WinFsp:** Trình điều khiển hệ thống tệp ảo cho Windows
- **Rclone:** Công cụ giao tiếp và đồng bộ với AWS S3

---

## 2. Thiết lập trên AWS Console

1. **Tạo tài khoản AWS Free Tier**
2. **Tạo S3 Bucket & Thư mục:**
   - Tạo Bucket `han-s3-mount-bucket` tại Region `ap-southeast-2`.
   - Tạo thư mục `aws_folder` bên trong Bucket.
3. **Tạo IAM User & Access Key:**
   - Tạo User `rclone-s3-user` với quyền `AmazonS3FullAccess`.
   - Tạo cặp khóa **Access Key** cho mục đích **Command Line Interface (CLI)** và lưu lại để cấu hình.

---

## 3. Cài đặt và Cấu hình trên Windows

### Bước 1: Cài đặt WinFsp và Rclone
Mở **Command Prompt (CMD)** hoặc **PowerShell** và chạy lần lượt 2 lệnh sau:

```powershell
winget install WinFsp.WinFsp
winget install Rclone.Rclone
```

*(Sau khi cài xong, mở lại một cửa sổ dòng lệnh mới để hệ thống nhận diện lệnh `rclone`).*

### Bước 2: Cấu hình Rclone (`rclone config`)
Chạy lệnh `rclone config` và thiết lập các thông số sau:
- **New remote (`n`):** Đặt tên `aws_s3`
- **Storage:** `s3` (Amazon S3 Compliant Storage Providers)
- **Provider:** `AWS` (Amazon Web Services S3)
- **env_auth:** `1` (`false`)
- **access_key_id:** `<YOUR_ACCESS_KEY_ID>`
- **secret_access_key:** `<YOUR_SECRET_ACCESS_KEY>`
- **region:** `ap-southeast-2`
- Các tùy chọn còn lại nhấn **Enter** để giữ mặc định, sau đó chọn `y` để lưu và `q` để thoát.

### Bước 3: Kiểm tra kết nối
```powershell
rclone lsd aws_s3:
```
Kết quả trả về tên bucket `han-s3-mount-bucket` là kết nối thành công.

---

## 4. Mount ổ đĩa và Kiểm thử

Chạy lệnh sau để mount thư mục `aws_folder` thành ổ đĩa `S:` trên Windows:

```powershell
rclone mount aws_s3:han-s3-mount-bucket/aws_folder S: --vfs-cache-mode full --dir-cache-time 5s
```

- `--vfs-cache-mode full`: Hỗ trợ đọc/ghi và chỉnh sửa file trực tiếp trên File Explorer.
- `--dir-cache-time 5s`: Làm mới danh sách thư mục mỗi 5 giây để đồng bộ nhanh khi kiểm thử.

**Kiểm tra:** Mở **This PC**, truy cập ổ `S:` và tạo tệp `aws_file.txt`. Tệp sẽ tự động đồng bộ lên `han-s3-mount-bucket/aws_folder/` trên AWS S3 Console.
