#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="451"
SKILL_SLUG="aia-n8n-business-workflow-design"
REPO_URL="https://github.com/vbc-official/aia-n8n-business-workflow-design.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Bản đồ quy trình nghiệp vụ (AS-IS / TO-BE)" "Mô tả sự kiện kích hoạt (Webhook/Cron), các hệ thống tham gia, điều kiện rẽ nhánh và đầu ra mong muốn."
  printf '  - %s: %s\n' "Tài liệu API & Rate Limit hệ thống đích" "Giới hạn số request/phút (RPM), cơ chế xác thực (OAuth2, Bearer, HMAC) và mã lỗi thường gặp của từng API."
  printf '  - %s: %s\n' "Khóa định danh chống trùng (Idempotency Key)" "Trường duy nhất dùng để kiểm tra trùng lặp (ví dụ: order_id, invoice_no, transaction_ref)."
  printf '  - %s: %s\n' "Kênh nhận cảnh báo & SLA xử lý sự cố" "Kênh Slack/Telegram/Email nhận alert khi lỗi, mức độ ưu tiên và thời gian cho phép retry tối đa."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] Sơ đồ kiến trúc luồng chính, Sub-workflow và Error Workflow kèm quy ước đặt tên node."
  printf '%s\n' "2. [ ] File JSON export của n8n workflow đã cấu hình sẵn Retry, Idempotency check và Error Trigger."
  printf '%s\n' "3. [ ] Bảng Dead-Letter Queue (DLQ) lưu bản ghi lỗi kèm trạng thái Replay (Pending / Resolved)."
  printf '%s\n' "4. [ ] Biên bản test 5 kịch bản lỗi biên (429, 500, timeout, duplicate payload, missing field)."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
