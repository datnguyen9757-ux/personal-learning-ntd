"""Chọn model cho worker (một nơi duy nhất):
  AGENT_LLM=claude    -> Claude Agent SDK (đăng nhập Claude Code trên máy), model CLAUDE_AGENT_MODEL (mặc định Haiku)
  AGENT_LLM=deepseek  -> DeepSeek nếu có DEEPSEEK_API_KEY (thiếu khóa thì dùng Claude)
  chưa đặt AGENT_LLM  -> TỰ ĐỘNG: có DEEPSEEK_API_KEY thì DeepSeek, KHÔNG thì Claude Agent SDK.
"""
import os


def mode() -> str:
    m = os.getenv("AGENT_LLM", "").strip().lower()
    if m == "claude": return m
    return "deepseek" if os.getenv("DEEPSEEK_API_KEY") else "claude"


def fell_back() -> bool:
    """Người dùng chọn deepseek nhưng thiếu khóa -> đang chạy bằng Claude."""
    return os.getenv("AGENT_LLM", "").strip().lower() == "deepseek" and not os.getenv("DEEPSEEK_API_KEY")
