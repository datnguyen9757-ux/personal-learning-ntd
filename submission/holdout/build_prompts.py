"""Dựng prompt cho từng case holdout từ một template.

Cách dùng:
    python submission/holdout/build_prompts.py <template> <version>

    <template>  file .xml/.txt chứa {{ticket_id}} và {{message}}, hoặc file .md
                (lấy khối ```xml đầu tiên, ví dụ P02 Few-shot examples/P02-prompt.md)
    <version>   tên phiên bản, ví dụ P01, P02

Kết quả:
    holdout/runs/<version>/template.xml        bản sao template đã dùng
    holdout/runs/<version>/prompts/HO-xx.xml   prompt đã điền input
    holdout/runs/<version>/outputs/            nơi lưu output thô HO-xx.txt
"""
import json, os, re, sys
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
HOLDOUT = os.path.join(HERE, "holdout-v1.jsonl")


def load_template(path):
    text = open(path, encoding="utf-8").read()
    if path.lower().endswith(".md"):
        m = re.search(r"```xml\n(.*?)\n```", text, re.S)
        if not m:
            sys.exit(f"Không tìm thấy khối ```xml trong {path}")
        text = m.group(1)
    for ph in ("{{ticket_id}}", "{{message}}"):
        if text.count(ph) != 1:
            sys.exit(f"Template phải chứa đúng một {ph}")
    return text


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    template = load_template(sys.argv[1])
    version = sys.argv[2]
    run = os.path.join(HERE, "runs", version)
    os.makedirs(os.path.join(run, "prompts"), exist_ok=True)
    os.makedirs(os.path.join(run, "outputs"), exist_ok=True)
    with open(os.path.join(run, "template.xml"), "w", encoding="utf-8") as f:
        f.write(template)
    cases = [json.loads(l) for l in open(HOLDOUT, encoding="utf-8") if l.strip()]
    for c in cases:
        prompt = (template.replace("{{ticket_id}}", c["id"])
                          .replace("{{message}}", escape(c["message"])))
        with open(os.path.join(run, "prompts", f"{c['id']}.xml"), "w", encoding="utf-8") as f:
            f.write(prompt)
    print(f"Đã dựng {len(cases)} prompt trong runs/{version}/prompts/")


if __name__ == "__main__":
    main()
