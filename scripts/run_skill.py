#!/usr/bin/env python3
"""Python runner and input validator for aia-n8n-business-workflow-design."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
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
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def export_markdown_report(payload: Dict[str, Any], out_path: Path) -> None:
    """Write a complete Markdown audit and checklist report to disk."""
    validation = validate_payload(payload)
    sections = [
        render_runbook(payload),
        "",
        "## Readiness Assessment",
        f"- Ready: {validation['ready']}",
        f"- Readiness Score: {validation['readinessPercent']}%",
        f"- Missing Fields: {', '.join(validation['missingFields']) or 'None'}",
        "",
        "## Key Rules & Guardrails",
    ]
    for rule in SKILL_SPEC["rules"]:
        sections.append(f"- {rule}")
    sections.append("")
    sections.append("## Common Pitfalls")
    for pitfall in SKILL_SPEC["pitfalls"]:
        sections.append(f"- {pitfall}")
    out_path.write_text("\n".join(sections) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
