"""Endpoint vận hành cho admin và cho agent quản lý (AGENT_API_KEY, xem auth.AGENT_ALLOWED): đọc + MỘT thao tác ghi duy nhất là dừng job đồng bộ.
Dùng chung logic với ops_server (MCP); không xoá, không có dữ liệu chuyến bay."""
import json
from fastapi import APIRouter, Query
from . import ops_server as ops

router = APIRouter()


@router.get("/api/admin/ops/status")
def ops_status(): return json.loads(ops.get_server_status())


@router.get("/api/admin/ops/collections")
def ops_collections(limit: int = Query(10, ge=1, le=50)): return json.loads(ops.get_collection_history(limit))


@router.get("/api/admin/ops/report")
def ops_report(hours: int = Query(24, ge=1, le=336)): return json.loads(ops.report_logs(hours))
