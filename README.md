# Website Thử Nghiệm & So Sánh 4 Mô Hình Phân Loại 27 Loài Nấm

Ứng dụng web tích hợp đồng thời 4 mô hình Deep Learning tự xây dựng từ đầu của nhóm (`DenseNet-201`, `VGG19-BN`, `MobileNetV4-Conv-Medium-SE`, `Res2Net50-v1b-CBAM`) theo kiến trúc phân tầng **Thin Controller – Fat Service – SRP**.

## 1. Cấu trúc thư mục
- `backend/`: **FastAPI (Python)** nạp trực tiếp 4 file `best.pt` trong `../MACHINE LEARNING/` (quản lý bằng `uv` tại `backend/.venv`).
- `frontend/`: **Vue 3 + Vite + Tailwind CSS**, tách `src/components/dungchung/` và `src/components/views/`, dùng alias `@/`.

## 2. Cách khởi chạy cục bộ (2 terminal)

### Terminal 1 — Khởi chạy Backend (cổng `8000`)
```powershell
cd website_demo\backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```
*(Đợi khoảng 3–5 giây để Backend nạp xong cả 4 file `best.pt` vào bộ nhớ.)*

### Terminal 2 — Khởi chạy Frontend Vue 3 (cổng `5173`)
```powershell
cd website_demo\frontend
npm run dev
```

Sau đó mở trình duyệt tại: **http://127.0.0.1:5173**

## 3. Tính năng chính
- **Dự đoán đồng thời 4 mô hình** trên cùng 1 ảnh nấm (hỗ trợ kéo-thả/chọn ảnh từ máy hoặc bấm chọn nhanh 8 ảnh mẫu đại diện từ tập Test).
- **Bật / tắt TTA (lật ngang)** trực tiếp trên giao diện.
- **Khối Đồng thuận (Consensus)** & **Cảnh báo an toàn** nếu có bất kỳ mô hình nào dự đoán loài nấm độc.
- **4 thẻ chi tiết Top-5 Softmax** kèm thời gian suy luận (`ms`) và **Bảng so sánh trực tiếp 4 mô hình**.
- **Tab Tổng quan Benchmark**: So sánh đầy đủ chỉ số trên tập Test 1.260 ảnh của cả 4 mô hình.
