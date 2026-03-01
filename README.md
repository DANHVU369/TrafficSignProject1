# 🚦 Hệ Thống Nhận Dạng Biển Báo Giao Thông - Local App

Ứng dụng desktop nhận dạng biển báo giao thông sử dụng **YOLOv8** và **PyQt5**.

## 📋 Thông Tin

- **Tác giả**: Vũ Công Danh - 96264 - CNT63CL
- **Giảng viên hướng dẫn**: Nguyễn Hữu Tuân
- **Trường**: VMU
- **Phiên bản**: 3.0

## 🏗️ Kiến Trúc

```
├── core/               # Logic phát hiện (YOLO, camera, config)
│   ├── detector.py     # YOLO detector
│   ├── camera.py       # Camera handler
│   ├── config.py       # Cấu hình
│   └── ...
├── ui/                 # Giao diện PyQt5
│   ├── main_window.py  # Cửa sổ chính
│   ├── upload_tab.py   # Tab tải ảnh
│   ├── webcam_tab.py   # Tab webcam
│   └── ...
├── demo_images/        # Ảnh demo
├── main_app.py         # Entry point
└── run.bat             # Script khởi chạy
```

## 🚀 Cài Đặt & Chạy

### 1. Cài đặt dependencies

```bash
pip install -r requirements.txt
```

### 2. Chạy ứng dụng

**Cách 1**: Chạy file bat
```bash
run.bat
```

**Cách 2**: Chạy bằng Python
```bash
python main_app.py
```

## 📊 Hiệu Năng Model

| Metric | Giá trị |
|--------|---------|
| mAP50 | 99.34% |
| mAP50-95 | 95.85% |
| Precision | 99.1% |
| Recall | 98.5% |
| Số lớp | 43 biển báo |

## 🛠️ Tính Năng

- ✅ Nhận dạng biển báo từ ảnh (upload)
- ✅ Nhận dạng qua webcam trực tiếp
- ✅ Chụp ảnh từ camera
- ✅ Xử lý batch (hàng loạt)
- ✅ Lịch sử nhận dạng
- ✅ Thống kê chi tiết
- ✅ Xuất báo cáo & nhãn
