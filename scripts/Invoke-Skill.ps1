<#
.SYNOPSIS
PowerShell runner for standalone skill repository aia-n8n-business-workflow-design.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/aia-n8n-business-workflow-design'
)

$ErrorActionPreference = 'Stop'
$SkillId = '451'
$SkillSlug = 'aia-n8n-business-workflow-design'
$RepoUrl = 'https://github.com/vbc-official/aia-n8n-business-workflow-design.git'

$RequiredInputs = @(
    @{ Field = 'Bản đồ quy trình nghiệp vụ (AS-IS / TO-BE)'; Detail = 'Mô tả sự kiện kích hoạt (Webhook/Cron), các hệ thống tham gia, điều kiện rẽ nhánh và đầu ra mong muốn.' },
    @{ Field = 'Tài liệu API & Rate Limit hệ thống đích'; Detail = 'Giới hạn số request/phút (RPM), cơ chế xác thực (OAuth2, Bearer, HMAC) và mã lỗi thường gặp của từng API.' },
    @{ Field = 'Khóa định danh chống trùng (Idempotency Key)'; Detail = 'Trường duy nhất dùng để kiểm tra trùng lặp (ví dụ: order_id, invoice_no, transaction_ref).' },
    @{ Field = 'Kênh nhận cảnh báo & SLA xử lý sự cố'; Detail = 'Kênh Slack/Telegram/Email nhận alert khi lỗi, mức độ ưu tiên và thời gian cho phép retry tối đa.' }
)
$Checklist = @(
    'Sơ đồ kiến trúc luồng chính, Sub-workflow và Error Workflow kèm quy ước đặt tên node.',
    'File JSON export của n8n workflow đã cấu hình sẵn Retry, Idempotency check và Error Trigger.',
    'Bảng Dead-Letter Queue (DLQ) lưu bản ghi lỗi kèm trạng thái Replay (Pending / Resolved).',
    'Biên bản test 5 kịch bản lỗi biên (429, 500, timeout, duplicate payload, missing field).'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Thiết kế luồng tự động hóa n8n doanh nghiệp có xử lý lỗi và Retry'
            Category = 'AI Agent, Tự động hóa & BI Dữ liệu'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
