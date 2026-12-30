# skills/

Mỗi skill là thư mục `skills/<tên>/SKILL.md` (frontmatter `name`, `description` + nội dung), cùng định dạng skill của Claude Code.

| Skill | Dùng bởi | Mục đích |
|---|---|---|
| incident-triage | log-analyst, issue-correlator | phân loại sự cố, quy tắc bằng chứng |
| data-quality-audit | data-quality | rà chất lượng dữ liệu |
| sales-report-brief | chat (Hỏi đáp) | khung tóm tắt báo cáo sales |

Worker nạp skill theo `skills:` trong `agents/specs/<worker>.md` (hàm `agents.skills.load_skill`); việc nạp được ghi thành sự kiện `skill` trong trace và hiện ở khung hoạt động.
