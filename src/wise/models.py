# src/wise/models.py
from dataclasses import dataclass, field
from enum import Enum


@dataclass
class Action:
    type: str
    parameters: dict
    raw_response: str = ""


@dataclass
class GovernanceResult:
    passed: bool
    layer: str
    rule_matched: str
    severity: str
    reason: str


class HITLState(Enum):
    PASS_THROUGH = "pass_through"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass
class HaltDecision:
    done: bool
    reason: str = ""
    feedback_override: str = ""


@dataclass
class ProgressSignature:
    files_hash: str
    test_status: str


@dataclass
class BlacklistRule:
    name: str
    pattern: str
    severity: str
    reason: str


@dataclass
class PathFenceConfig:
    blocked_patterns: list[str] = field(default_factory=lambda: [".env", ".git/", "~/.ssh/", "/etc/"])


@dataclass
class HITLRule:
    name: str
    condition: dict = field(default_factory=dict)


@dataclass
class TestResult:
    passed: bool
    total: int = 0
    failed: int = 0
    failures: list[dict] = field(default_factory=list)

    @property
    def has_failures(self) -> bool:
        return self.failed > 0

    @property
    def failed_tests(self) -> list[str]:
        return [f["name"] for f in self.failures]


@dataclass
class AgentState:
    task: str
    iteration: int = 0
    messages: list[dict] = field(default_factory=list)
    last_action: Action | None = None
    progress_history: list[ProgressSignature] = field(default_factory=list)
    elapsed_time: float = 0.0
    token_usage: int = 0
    latest_test_result: TestResult | None = None
    files_changed: list[str] = field(default_factory=list)

    @property
    def no_progress_count(self) -> int:
        if len(self.progress_history) < 2:
            return 0
        count = 0
        for i in range(len(self.progress_history) - 1, 0, -1):
            if self.progress_history[i] == self.progress_history[i - 1]:
                count += 1
            else:
                break
        return count


@dataclass
class SessionLog:
    timestamp: str
    task: str
    outcome: str
    files_changed: list[str] = field(default_factory=list)
    iterations: int = 0
    governance_events: list[dict] = field(default_factory=list)
