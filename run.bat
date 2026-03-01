@echo off
chcp 65001 >nul
title Chương trình nhận diện biển báo- YOLOv8
color 0A

echo ==========================================
echo      Chương trình nhận diện biển báo - YOLOv8
echo      Phát triển bởi: Vũ Công Danh - 96264
echo      Giảng viên hướng dẫn: Nguyễn Hữu Tuân 
echo ==========================================
echo.

REM === Kích hoạt môi trường ảo (nếu có) ===
if exist "..\venv\Scripts\activate.bat" (
    echo  Đang kích hoạt môi trường ảo...
    call ..\venv\Scripts\activate.bat
) else (
    echo   Không tìm thấy môi trường ảo. Sử dụng Python hệ thống.
)

REM === Kiểm tra Python có sẵn không ===
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo  Python chưa được cài đặt hoặc chưa thêm vào PATH.
    echo Vui lòng cài đặt Python 3.9+ và chạy lại.
    pause
    exit /b
)

REM === Chạy chương trình chính ===
echo.
echo Đang khởi động ứng dụng...
echo ------------------------------------------
python main_app.py
echo ------------------------------------------
echo.
echo  Ứng dụng đã kết thúc hoặc bị dừng.
echo (Đóng cửa sổ này hoặc nhấn phím bất kỳ để thoát)
pause >nul
