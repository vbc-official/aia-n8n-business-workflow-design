# Thiết kế luồng tự động hóa n8n doanh nghiệp có xử lý lỗi và Retry

> **Nhóm chuyên môn:** AI Agent, Tự động hóa & BI Dữ liệu | **Kho độc lập:** `vbc-official/aia-n8n-business-workflow-design` | **Giấy phép:** MIT

Thiết kế kiến trúc luồng tự động hóa doanh nghiệp trên n8n (hoặc Make) đạt chuẩn sản xuất: tách sub-workflow, xử lý lỗi bằng Error Trigger, cấu hình Retry với Exponential Backoff, Idempotency Key chống trùng dữ liệu và cảnh báo Dead-Letter Queue.

---

## 1. Chức năng cốt lõi của Skill

Skill này giúp AI Agent và người dùng thực hiện trọn vẹn nghiệp vụ **Thiết kế luồng tự động hóa n8n doanh nghiệp có xử lý lỗi và Retry** theo quy trình chuẩn hóa:
1. **Kiểm tra & thu thập đủ đầu vào bắt buộc:** Tự động rà soát 4 trường dữ liệu đầu vào trước khi xử lý.
2. **Thực thi theo quy trình 5 bước chuẩn:** Dẫn dắt từng bước từ phân tích điều kiện, áp dụng căn cứ pháp lý đến hoàn thiện hồ sơ/kết quả đầu ra.
3. **Kiểm soát rủi ro & nghiệm thu:** Áp dụng các quy tắc kiểm soát bắt buộc, cảnh báo lỗi thường gặp và xuất checklist nghiệm thu 4 điểm.

## 2. Khi nào kích hoạt & Câu lệnh gọi mẫu

- Doanh nghiệp cần xây dựng luồng tự động hóa n8n kết nối nhiều hệ thống (CRM, ERP, Google Sheets, Slack/Telegram, Email) chạy ổn định ở môi trường production.
- Luồng tự động hóa hiện tại hay bị treo, mất dữ liệu khi API bên thứ ba trả lỗi 429/500 hoặc tạo bản ghi trùng lặp khi chạy lại.
- Đội ngũ vận hành cần chuẩn hóa quy ước đặt tên node, quản lý credentials và giám sát lỗi tập trung cho toàn bộ các workflow.

**Ví dụ câu lệnh gọi AI Agent (Prompt mẫu):**
- *"Áp dụng skill `aia-n8n-business-workflow-design` để thực hiện: Thiết kế luồng tự động hóa n8n doanh nghiệp có xử lý lỗi và Retry."*
- *"Kiểm tra dữ liệu đầu vào và lập checklist nghiệm thu cho nghiệp vụ Thiết kế luồng tự động hóa n8n doanh nghiệp có xử lý lỗi và Retry."*
- *"Hướng dẫn chi tiết từng bước và cảnh báo lỗi thường gặp khi làm Thiết kế luồng tự động hóa n8n doanh nghiệp có xử lý lỗi và Retry."*

## 3. Căn cứ pháp lý & Chuẩn nghiệp vụ

- Nguyên tắc thiết kế hệ thống phân tán tin cậy: Idempotency, Exponential Backoff with Jitter và Dead-Letter Queue (DLQ).
- Tài liệu kiến trúc chính thức của n8n về Error Workflow, Sub-workflow modularization và Queue Mode (Redis/Worker).
- Tiêu chuẩn an toàn thông tin nội bộ: tách biệt môi trường Staging/Production và không hardcode API Key trong node Code/HTTP.

## 4. Dữ liệu đầu vào cần chuẩn bị

| Trường dữ liệu | Mô tả & Yêu cầu cụ thể |
| :--- | :--- |
| **Bản đồ quy trình nghiệp vụ (AS-IS / TO-BE)** | Mô tả sự kiện kích hoạt (Webhook/Cron), các hệ thống tham gia, điều kiện rẽ nhánh và đầu ra mong muốn. |
| **Tài liệu API & Rate Limit hệ thống đích** | Giới hạn số request/phút (RPM), cơ chế xác thực (OAuth2, Bearer, HMAC) và mã lỗi thường gặp của từng API. |
| **Khóa định danh chống trùng (Idempotency Key)** | Trường duy nhất dùng để kiểm tra trùng lặp (ví dụ: order_id, invoice_no, transaction_ref). |
| **Kênh nhận cảnh báo & SLA xử lý sự cố** | Kênh Slack/Telegram/Email nhận alert khi lỗi, mức độ ưu tiên và thời gian cho phép retry tối đa. |

**Mẫu JSON đầu vào (`input.json`):**
```json
{
  "Bản đồ quy trình nghiệp vụ (AS-IS / TO-BE)": "<Mô tả sự kiện kích hoạt (Webhook/Cron), các hệ t>",
  "Tài liệu API & Rate Limit hệ thống đích": "<Giới hạn số request/phút (RPM), cơ chế xác thực >",
  "Khóa định danh chống trùng (Idempotency Key)": "<Trường duy nhất dùng để kiểm tra trùng lặp (ví d>",
  "Kênh nhận cảnh báo & SLA xử lý sự cố": "<Kênh Slack/Telegram/Email nhận alert khi lỗi, mứ>"
}
```

## 5. Quy trình thực hiện chi tiết từng bước

### Bước 1: Phân rã luồng chính và Sub-workflow theo đơn vị nghiệp vụ
  - Tách phần tiếp nhận sự kiện (Webhook/Schedule Trigger) khỏi phần xử lý logic nặng để Webhook phản hồi HTTP 200 nhanh dưới 2 giây, tránh timeout từ phía gửi.
  - Đóng gói các tác vụ lặp lại (gửi thông báo, ghi log, chuẩn hóa SĐT/ngày tháng) thành các Sub-workflow dùng chung thông qua node Execute Workflow.

### Bước 2: Thiết lập cơ chế chống trùng lặp (Idempotency) và kiểm soát tốc độ
  - Kiểm tra sự tồn tại của Idempotency Key trong cơ sở dữ liệu/Redis hoặc Google Sheets trước khi thực hiện thao tác ghi (Create/Update) để tránh nhân đôi đơn hàng.
  - Chèn node Split In Batches kết hợp Wait giữa các batch khi gọi API có Rate Limit thấp nhằm ngăn lỗi 429 Too Many Requests.

### Bước 3: Cấu hình Retry thông minh và xử lý lỗi cục bộ
  - Bật chế độ Retry On Fail trên các node HTTP Request/Integration quan trọng với số lần thử lại 3-5 lần và thời gian chờ tăng dần.
  - Với các lỗi có thể bỏ qua hoặc cần rẽ nhánh riêng (ví dụ 404 Not Found), cấu hình On Error = Continue (using error output) để xử lý mượt mà không làm gãy cả batch.

### Bước 4: Xây dựng Global Error Workflow và Dead-Letter Queue (DLQ)
  - Tạo một Error Workflow riêng bắt sự kiện từ Error Trigger, trích xuất workflow name, execution URL, node bị lỗi và payload đầu vào.
  - Gửi cảnh báo có cấu trúc về kênh kỹ thuật (Slack/Telegram) đồng thời lưu payload lỗi vào bảng DLQ (Postgres/Airtable/Google Sheets) để có thể replay sau khi sửa lỗi.

### Bước 5: Kiểm thử tải, ẩn danh log và bàn giao vận hành
  - Chạy test với các kịch bản biên: payload rỗng, sai kiểu dữ liệu, API timeout 504, lỗi 429 và chạy lại cùng một webhook 2 lần liên tiếp.
  - Bật chế độ chỉ lưu execution lỗi ở môi trường production (hoặc tự động prune log sau 7-14 ngày) và ghi tài liệu hướng dẫn khôi phục từ DLQ.

## 6. Công thức, Định mức & Quy tắc kiểm soát

- Công thức thời gian chờ Retry: Wait(n) = min(Max_Delay, Base_Delay * 2^(n-1)) + Random_Jitter (ví dụ: 2s, 4s, 8s, 16s).
- Quy tắc Webhook-Ack: Mọi Webhook nhận sự kiện thanh toán hoặc đơn hàng phải trả HTTP 200/202 trước khi chạy các bước gọi LLM hoặc xuất PDF mất > 3 giây.
- Quy tắc bảo mật Credentials: 100% token/mật khẩu phải lưu trong n8n Credentials Vault, cấm lưu plaintext trong node Code hoặc Sticky Note.

## 7. Lỗi thường gặp & Checklist nghiệm thu

### Lỗi thực tế cần tránh
- [!] Để một workflow khổng lồ > 50 node trong một canvas duy nhất khiến khó bảo trì, chậm UI và không tái sử dụng được.
- [!] Bật Retry trên node không có Idempotency (ví dụ node chuyển tiền hoặc gửi email), gây gửi trùng 3-5 lần cho khách hàng khi mạng chập chờn.
- [!] Không tách Error Workflow khiến luồng lỗi âm thầm nhiều ngày mà không ai biết cho đến khi khách hàng phản ánh.

### Checklist đầu ra bắt buộc
- [ ] Sơ đồ kiến trúc luồng chính, Sub-workflow và Error Workflow kèm quy ước đặt tên node.
- [ ] File JSON export của n8n workflow đã cấu hình sẵn Retry, Idempotency check và Error Trigger.
- [ ] Bảng Dead-Letter Queue (DLQ) lưu bản ghi lỗi kèm trạng thái Replay (Pending / Resolved).
- [ ] Biên bản test 5 kịch bản lỗi biên (429, 500, timeout, duplicate payload, missing field).

## 8. Hướng dẫn Cài đặt & Cấu trúc Kho

### Cài đặt trực tiếp vào dự án / công cụ AI
```bash
git clone https://github.com/vbc-official/aia-n8n-business-workflow-design.git
```

- **Antigravity Plugin:** chép thư mục này vào `%USERPROFILE%\.gemini\config\plugins\aia-n8n-business-workflow-design` (Windows) hoặc `~/.gemini/config/plugins/aia-n8n-business-workflow-design` (macOS/Linux).
- **Standalone Skill (Antigravity / Claude Code / Codex / Cursor / Gemini CLI):** chép `skills/aia-n8n-business-workflow-design/` vào `.agents/skills/aia-n8n-business-workflow-design` hoặc `.claude/skills/aia-n8n-business-workflow-design`.

### Cấu trúc tệp trong Repository
```text
aia-n8n-business-workflow-design/
├── SKILL.md                              # Hướng dẫn chuẩn cho AI Agent (YAML + 6 mục)
├── skills/aia-n8n-business-workflow-design/SKILL.md         # Bản tương thích Plugin/Agents
├── plugin.json                           # Metadata Antigravity Plugin
├── README.md                             # Tài liệu hướng dẫn đầy đủ
└── assets/icon.svg
```

## Giấy phép

MIT License - Copyright (c) 2026 Vietnam Enterprise Community Development Co., Ltd. (VBC).
