# Giao viec D-002

## Muc tieu
Gom cac issue nguoi dung bao cung chu de

## Pham vi
- Duoc: fixtures/issues.json
- Cam: doc log, ghi

## Input
{"day": "2026-12-30"}

## Tool
list_issues

## Output bat buoc
Cac khoa: groups, ungrouped, confidence, summary, evidence; `evidence` khong duoc rong.

## Dieu kien dung
{"max_turns": 5, "max_tokens": 4000, "max_seconds": 30}

## Dac ta may doc
```json
{
 "id": "D-002",
 "goal": "Gom cac issue nguoi dung bao cung chu de",
 "scope": {
  "allowed": [
   "fixtures/issues.json"
  ],
  "forbidden": [
   "doc log",
   "ghi"
  ]
 },
 "inputs": {
  "day": "2026-12-30"
 },
 "tools": [
  "list_issues"
 ],
 "output_schema": {
  "required": [
   "groups",
   "ungrouped",
   "confidence",
   "summary",
   "evidence"
  ],
  "types": {
   "groups": "list",
   "evidence": "list"
  }
 },
 "stop_conditions": {
  "max_turns": 5,
  "max_tokens": 4000,
  "max_seconds": 30
 },
 "depends_on": [],
 "subagent": "issue-correlator"
}
```
