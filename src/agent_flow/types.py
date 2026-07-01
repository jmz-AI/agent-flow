"""Core type definitions for agent-flow."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional


class ExecutionMode(Enum):
    """How agents within a phase execute."""
    PARALLEL = "parallel"    # Run independently, merge results
    SERIAL = "serial"        # Run one after another, each sees prior results
    SINGLE = "single"        # Single agent


class AgentRole(Enum):
    """Standard agent roles in the topology."""
    COMPREHENSION = "comprehension"  # Read & understand (parallel)
    PRODUCER = "producer"            # Produce output (serial)
    REVIEWER = "reviewer"            # Review & critique (parallel)
    ARBITER = "arbiter"              # Resolve conflicts & finalize


@dataclass
class QualityGate:
    """A checkpoint that must pass before advancing to the next phase."""
    name: str
    checks: List[str]          # Human-readable check items
    auto_check: Optional[Callable[[Dict], bool]] = None  # Programmatic check

    def evaluate(self, context: Dict) -> bool:
        """Evaluate all checks. Returns True if gate passes."""
        if self.auto_check:
            return self.auto_check(context)
        return True  # Manual gates pass by default


@dataclass
class AgentTask:
    """A unit of work dispatched to a sub-agent."""
    agent_id: str
    role: AgentRole
    description: str                  # What this agent should do
    input_artifacts: List[str] = field(default_factory=list)  # Files/paths to read
    output_path: Optional[str] = None  # Where to write output
    forbidden: List[str] = field(default_factory=list)  # Things NOT to do
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PhaseResult:
    """Result of executing one pipeline phase."""
    phase_name: str
    status: str = ""                   # "completed", "partial", "failed"
    agent_outputs: Dict[str, Any] = field(default_factory=dict)
    artifacts: List[str] = field(default_factory=list)  # Paths to produced files
    issues: List[str] = field(default_factory=list)     # Problems found
    gate_passed: bool = False


@dataclass
class PipelineConfig:
    """Configuration for a multi-agent pipeline."""
    name: str
    description: str = ""
    phases: List["Phase"] = field(default_factory=list)
    knowledge_base_dir: str = "kb"
    max_retries: int = 2
