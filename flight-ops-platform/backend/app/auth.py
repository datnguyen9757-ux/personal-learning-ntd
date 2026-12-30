"""KHÔNG CÓ đăng nhập: mọi request tới API đều được coi là quản trị viên cục bộ ("local").

Hệ quả cần biết: ai kết nối được tới cổng của server đều dùng được mọi chức năng (xem log, sửa issue, dừng đồng bộ, chạy orchestrator tốn lượt Claude).
Vì vậy server chỉ nên lắng nghe 127.0.0.1 (mặc định của start.ps1/uvicorn); đừng mở cổng ra mạng ngoài / đừng bind 0.0.0.0 khi chưa có lớp bảo vệ khác.
"""
import re
from fastapi import APIRouter, Request

router = APIRouter()
LOCAL_USER = "local"


@router.get("/api/auth/me")
def me(request: Request):
    return {"username": LOCAL_USER, "role": "admin"}


async def auth_middleware(request: Request, call_next):
    # sid: mã phiên do trình duyệt tự sinh (header X-Session-Id) — chỉ để gom hoạt động của một phiên xem; KHÔNG phải xác thực.
    sid = request.headers.get("x-session-id", "")
    request.state.user, request.state.sid, request.state.role = LOCAL_USER, (sid if re.fullmatch(r"[A-Za-z0-9_-]{6,40}", sid) else None), "admin"
    return await call_next(request)
