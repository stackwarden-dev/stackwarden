from __future__ import annotations

import pytest

from stackwarden.safety import ApprovalPolicy, Risk, deny


def test_default_policy_allows_reads_only() -> None:
    policy = ApprovalPolicy()

    assert policy.allows(Risk.READ, "list") is True
    assert policy.allows(Risk.WRITE, "restart") is False
    assert policy.allows(Risk.DESTRUCTIVE, "remove") is False


def test_deny_refuses_everything() -> None:
    assert deny("anything") is False


@pytest.mark.parametrize("answer", [True, False])
def test_confirm_decides_above_the_auto_approve_level(answer: bool) -> None:
    asked: list[str] = []

    def confirm(summary: str) -> bool:
        asked.append(summary)
        return answer

    policy = ApprovalPolicy(auto_approve=Risk.READ, confirm=confirm)

    assert policy.allows(Risk.WRITE, "restart web") is answer
    assert asked == ["restart web"]


def test_confirm_is_not_consulted_at_or_below_the_auto_approve_level() -> None:
    def confirm(_summary: str) -> bool:
        raise AssertionError("confirm must not be called")

    policy = ApprovalPolicy(auto_approve=Risk.WRITE, confirm=confirm)

    assert policy.allows(Risk.READ, "list") is True
    assert policy.allows(Risk.WRITE, "restart web") is True


def test_destructive_actions_still_need_confirmation_when_writes_are_auto_approved() -> None:
    policy = ApprovalPolicy(auto_approve=Risk.WRITE)

    assert policy.allows(Risk.DESTRUCTIVE, "remove web") is False
