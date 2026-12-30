# Giao viec D-001

## Muc tieu
Tim nguyen nhan cac loi 5xx trong log hom nay

## Pham vi
- Duoc: fixtures/access.jsonl, fixtures/server.jsonl
- Cam: ghi file, doc issue

## Input
{"window": "2026-12-30T14:00-14:10"}

## Tool
search_access, search_server

## Output bat buoc
Cac khoa: cause, first_error_ts, affected_path, error_count, confidence, summary, evidence; `evidence` khong duoc rong.

## Dieu kien dung
{"max_turns": 5, "max_tokens": 4000, "max_seconds": 30}

## Dac ta may doc
```json
{
 "id": "D-001",
 "goal": "Tim nguyen nhan cac loi 5xx trong log hom nay",
 "scope": {
  "allowed": [
   "fixtures/access.jsonl",
   "fixtures/server.jsonl"
  ],
  "forbidden": [
   "ghi file",
   "doc issue"
  ]
 },
 "inputs": {
  "window": "2026-12-30T14:00-14:10"
 },
 "tools": [
  "search_access",
  "search_server"
 ],
 "output_schema": {
  "required": [
   "cause",
   "first_error_ts",
   "affected_path",
   "error_count",
   "confidence",
   "summary",
   "evidence"
  ],
  "types": {
   "error_count": "int",
   "evidence": "list"
  }
 },
 "stop_conditions": {
  "max_turns": 5,
  "max_tokens": 4000,
  "max_seconds": 30
 },
 "depends_on": [],
 "subagent": "log-analyst"
}
```
