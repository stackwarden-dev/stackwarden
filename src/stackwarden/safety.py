from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import IntEnum


class Risk(IntEnum):
    READ = 0
    WRITE = 1
    DESTRUCTIVE = 2


Confirm = Callable[[str], bool]


def deny(_summary: str) -> bool:
    return False


@dataclass(frozen=True)
class ApprovalPolicy:
    auto_approve: Risk = Risk.READ
    confirm: Confirm = deny

    def allows(self, risk: Risk, summary: str) -> bool:
        if risk <= self.auto_approve:
            return True
        return self.confirm(summary)
