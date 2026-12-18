import fs from "node:fs";
import path from "node:path";

export interface SkillInputSpec {
  field: string;
  detail: string;
}

export interface WorkflowStepSpec {
  stepTitle: string;
  actions: string[];
}

export interface SkillSpecification {
  id: string;
  slug: string;
  title: string;
  description: string;
  category: string;
  language: string;
  inputsRequired: SkillInputSpec[];
  workflowSteps: WorkflowStepSpec[];
  rules: string[];
  pitfalls: string[];
  checklist: string[];
}

export interface ValidationSummary {
  slug: string;
  ready: boolean;
  readinessPercent: number;
  presentFields: string[];
  missingFields: string[];
}

export const SKILL_SPEC: SkillSpecification = {
  "id": "451",
  "slug": "aia-n8n-business-workflow-design",
  "title": "Thiết kế luồng tự động hóa n8n doanh nghiệp có xử lý lỗi và Retry",
  "description": "Thiết kế kiến trúc luồng tự động hóa doanh nghiệp trên n8n (hoặc Make) đạt chuẩn sản xuất: tách sub-workflow, xử lý lỗi bằng Error Trigger, cấu hình Retry với Exponential Backoff, Idempotency Key chống trùng dữ liệu và cảnh báo Dead-Letter Queue.",
  "category": "AI Agent, Tự động hóa & BI Dữ liệu",
  "language": "vi",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Bản đồ quy trình nghiệp vụ (AS-IS / TO-BE)",
      "detail": "Mô tả sự kiện kích hoạt (Webhook/Cron), các hệ thống tham gia, điều kiện rẽ nhánh và đầu ra mong muốn."
    },
    {
      "field": "Tài liệu API & Rate Limit hệ thống đích",
      "detail": "Giới hạn số request/phút (RPM), cơ chế xác thực (OAuth2, Bearer, HMAC) và mã lỗi thường gặp của từng API."
    },
    {
      "field": "Khóa định danh chống trùng (Idempotency Key)",
      "detail": "Trường duy nhất dùng để kiểm tra trùng lặp (ví dụ: order_id, invoice_no, transaction_ref)."
    },
    {
      "field": "Kênh nhận cảnh báo & SLA xử lý sự cố",
      "detail": "Kênh Slack/Telegram/Email nhận alert khi lỗi, mức độ ưu tiên và thời gian cho phép retry tối đa."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Phân rã luồng chính và Sub-workflow theo đơn vị nghiệp vụ",
      "actions": [
        "Tách phần tiếp nhận sự kiện (Webhook/Schedule Trigger) khỏi phần xử lý logic nặng để Webhook phản hồi HTTP 200 nhanh dưới 2 giây, tránh timeout từ phía gửi.",
        "Đóng gói các tác vụ lặp lại (gửi thông báo, ghi log, chuẩn hóa SĐT/ngày tháng) thành các Sub-workflow dùng chung thông qua node Execute Workflow."
      ]
    },
    {
      "stepTitle": "Thiết lập cơ chế chống trùng lặp (Idempotency) và kiểm soát tốc độ",
      "actions": [
        "Kiểm tra sự tồn tại của Idempotency Key trong cơ sở dữ liệu/Redis hoặc Google Sheets trước khi thực hiện thao tác ghi (Create/Update) để tránh nhân đôi đơn hàng.",
        "Chèn node Split In Batches kết hợp Wait giữa các batch khi gọi API có Rate Limit thấp nhằm ngăn lỗi 429 Too Many Requests."
      ]
    },
    {
      "stepTitle": "Cấu hình Retry thông minh và xử lý lỗi cục bộ",
      "actions": [
        "Bật chế độ Retry On Fail trên các node HTTP Request/Integration quan trọng với số lần thử lại 3-5 lần và thời gian chờ tăng dần.",
        "Với các lỗi có thể bỏ qua hoặc cần rẽ nhánh riêng (ví dụ 404 Not Found), cấu hình On Error = Continue (using error output) để xử lý mượt mà không làm gãy cả batch."
      ]
    },
    {
      "stepTitle": "Xây dựng Global Error Workflow và Dead-Letter Queue (DLQ)",
      "actions": [
        "Tạo một Error Workflow riêng bắt sự kiện từ Error Trigger, trích xuất workflow name, execution URL, node bị lỗi và payload đầu vào.",
        "Gửi cảnh báo có cấu trúc về kênh kỹ thuật (Slack/Telegram) đồng thời lưu payload lỗi vào bảng DLQ (Postgres/Airtable/Google Sheets) để có thể replay sau khi sửa lỗi."
      ]
    },
    {
      "stepTitle": "Kiểm thử tải, ẩn danh log và bàn giao vận hành",
      "actions": [
        "Chạy test với các kịch bản biên: payload rỗng, sai kiểu dữ liệu, API timeout 504, lỗi 429 và chạy lại cùng một webhook 2 lần liên tiếp.",
        "Bật chế độ chỉ lưu execution lỗi ở môi trường production (hoặc tự động prune log sau 7-14 ngày) và ghi tài liệu hướng dẫn khôi phục từ DLQ."
      ]
    }
  ],
  "rules": [
    "Công thức thời gian chờ Retry: Wait(n) = min(Max_Delay, Base_Delay * 2^(n-1)) + Random_Jitter (ví dụ: 2s, 4s, 8s, 16s).",
    "Quy tắc Webhook-Ack: Mọi Webhook nhận sự kiện thanh toán hoặc đơn hàng phải trả HTTP 200/202 trước khi chạy các bước gọi LLM hoặc xuất PDF mất > 3 giây.",
    "Quy tắc bảo mật Credentials: 100% token/mật khẩu phải lưu trong n8n Credentials Vault, cấm lưu plaintext trong node Code hoặc Sticky Note."
  ],
  "pitfalls": [
    "Để một workflow khổng lồ > 50 node trong một canvas duy nhất khiến khó bảo trì, chậm UI và không tái sử dụng được.",
    "Bật Retry trên node không có Idempotency (ví dụ node chuyển tiền hoặc gửi email), gây gửi trùng 3-5 lần cho khách hàng khi mạng chập chờn.",
    "Không tách Error Workflow khiến luồng lỗi âm thầm nhiều ngày mà không ai biết cho đến khi khách hàng phản ánh."
  ],
  "checklist": [
    "Sơ đồ kiến trúc luồng chính, Sub-workflow và Error Workflow kèm quy ước đặt tên node.",
    "File JSON export của n8n workflow đã cấu hình sẵn Retry, Idempotency check và Error Trigger.",
    "Bảng Dead-Letter Queue (DLQ) lưu bản ghi lỗi kèm trạng thái Replay (Pending / Resolved).",
    "Biên bản test 5 kịch bản lỗi biên (429, 500, timeout, duplicate payload, missing field)."
  ]
};

export function createInputTemplate(): Record<string, string> {
  const template: Record<string, string> = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    template[item.field] = "";
  }
  return template;
}

export function validateSkillInput(payload: Record<string, unknown>): ValidationSummary {
  const presentFields: string[] = [];
  const missingFields: string[] = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const raw = payload[item.field];
    const hasValue = raw !== undefined && raw !== null && String(raw).trim().length > 0;
    if (hasValue) presentFields.push(item.field);
    else missingFields.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const readinessPercent = total > 0 ? Math.round((presentFields.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missingFields.length === 0, readinessPercent, presentFields, missingFields };
}

function runCli(): void {
  const args = process.argv.slice(2);
  if (args.includes("--checklist")) {
    console.log(SKILL_SPEC.checklist.map((item, idx) => `${idx + 1}. [ ] ${item}`).join("\n"));
    return;
  }
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const outPath = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(outPath, JSON.stringify(createInputTemplate(), null, 2) + "\n", "utf8");
    console.log("Wrote template:", outPath);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const parsed = JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")) as Record<string, unknown>;
    const result = validateSkillInput(parsed);
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    inputs: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (process.argv[1] && process.argv[1].endsWith("skill_runner.ts")) {
  runCli();
}
