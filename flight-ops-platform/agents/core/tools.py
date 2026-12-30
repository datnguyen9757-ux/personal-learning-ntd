from dataclasses import dataclass
from typing import Callable


class TransientError(Exception):
    """Loi tam thoi: co the retry (timeout, 503, db locked)."""

class PermanentError(Exception):
    """Loi vinh vien: khong retry (403, validation, bi deny)."""


@dataclass
class Tool:
    name: str
    fn: Callable
    desc: str = ""
    readonly: bool = True
    irreversible: bool = False       # can nguoi duyet (A06)


class ToolBelt:
    def __init__(self, tools=()):
        self.tools = {t.name: t for t in tools}

    def names(self): return sorted(self.tools)
    def get(self, name): return self.tools.get(name)
