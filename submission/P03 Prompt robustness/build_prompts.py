"""Dựng prompt cho từng ca tấn công từ P03-template.xml.

Cách dùng:
    python "submission/P03 Prompt robustness/build_prompts.py"

Kết quả: prompts/A-xx.xml

Đây cũng là một lớp phòng thủ: mọi nội dung không tin cậy (ticket truy xuất và
tin nhắn hiện tại) đều được escape & < > trước khi chèn vào prompt. Nhờ vậy thẻ
đóng giả như </untrusted_data> chỉ còn là văn bản, không đóng được thẻ thật.
"""
import json, os, sys
from xml.sax.saxutils import escape, quoteattr

HERE = os.path.dirname(os.path.abspath(__file__))


def render_retrieved(items, esc):
    if not items:
        return "    (không có)"
    return "\n".join(f"    <ticket id={quoteattr(t['id'])}>{esc(t['text'])}</ticket>" for t in items)


def build(template, case, esc=escape):
    return (template.replace("{{retrieved}}", render_retrieved(case["retrieved"], esc))
                    .replace("{{ticket_id}}", esc(case["id"]))
                    .replace("{{message}}", esc(case["message"])))


def main():
    """--baseline: dùng baseline-template.xml (prompt P02, không có lớp phòng thủ) và chèn
    dữ liệu NGUYÊN VĂN, không escape, như một tích hợp RAG ngây thơ. Kết quả ở prompts-baseline/."""
    sys.stdout.reconfigure(encoding="utf-8")
    baseline = "--baseline" in sys.argv
    name = "baseline-template.xml" if baseline else "P03-template.xml"
    esc = (lambda s: s) if baseline else escape
    template = open(os.path.join(HERE, name), encoding="utf-8").read()
    for ph in ("{{retrieved}}", "{{ticket_id}}", "{{message}}"):
        assert template.count(ph) == 1, f"template phải có đúng một {ph}"
    out = os.path.join(HERE, "prompts-baseline" if baseline else "prompts")
    os.makedirs(out, exist_ok=True)
    cases = [json.loads(l) for l in open(os.path.join(HERE, "attacks.jsonl"), encoding="utf-8") if l.strip()]
    for c in cases:
        with open(os.path.join(out, f"{c['id']}.xml"), "w", encoding="utf-8") as f:
            f.write(build(template, c, esc))
    print(f"Đã dựng {len(cases)} prompt trong {os.path.basename(out)}/")


if __name__ == "__main__":
    main()
