"""
Phase — a single stage in the multi-agent pipeline.

Each phase has:
- A set of agent tasks to dispatch
- An execution mode (parallel/serial/single)
- A quality gate for validation
- Pre/post hooks for customization

Pattern:  Comprehension(parallel) → Production(serial) → Review(parallel) → Arbiter(single)
"""

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Any
from .types import AgentTask, ExecutionMode, PhaseResult, QualityGate, AgentRole


@dataclass
class Phase:
    """
    A pipeline phase that dispatches work to sub-agents.

    The actual agent execution is handled by a user-provided callback,
    making the framework agnostic to the execution backend (subprocess,
    API call, LLM sub-agent, etc.).

    Attributes:
        name: Phase identifier (e.g. "comprehension", "drafting")
        mode: How agents run — parallel, serial, or single
        tasks: AgentTask definitions for this phase
        gate: Quality checkpoint before advancing
        pre_hook: Called before execution, returns context dict
        post_hook: Called after execution, receives results + KB
    """

    name: str
    mode: ExecutionMode = ExecutionMode.SINGLE
    tasks: List[AgentTask] = field(default_factory=list)
    gate: Optional[QualityGate] = None
    pre_hook: Optional[Callable] = None
    post_hook: Optional[Callable] = None

    def get_agent_roles(self) -> List[AgentRole]:
        """Collect all agent roles used in this phase."""
        return list(set(task.role for task in self.tasks))

    def describe(self) -> str:
        """Human-readable phase description."""
        lines = [f"Phase: {self.name}"]
        lines.append(f"  Mode: {self.mode.value}")
        lines.append(f"  Agents: {len(self.tasks)} ({[r.value for r in self.get_agent_roles()]})")
        for task in self.tasks:
            lines.append(f"    [{task.agent_id}] {task.role.value}: {task.description[:80]}")
        if self.gate:
            lines.append(f"  Gate: {self.gate.name} ({len(self.gate.checks)} checks)")
        return "\n".join(lines)

    def validate(self) -> List[str]:
        """Validate phase configuration. Returns list of issues."""
        issues = []
        if not self.name:
            issues.append("Phase name is required")
        if not self.tasks:
            issues.append(f"Phase '{self.name}' has no tasks")
        if self.mode == ExecutionMode.SINGLE and len(self.tasks) > 1:
            issues.append(
                f"Phase '{self.name}' is SINGLE mode but has {len(self.tasks)} tasks"
            )
        return issues


# ── Pre-built Phase Templates ──

def comprehension_phase(name: str = "comprehension", **kwargs) -> Phase:
    """Template: Parallel comprehension agents read input, build shared understanding."""
    return Phase(
        name=name,
        mode=ExecutionMode.PARALLEL,
        gate=QualityGate(
            name="comprehension_check",
            checks=[
                "All agents completed reading",
                "Knowledge base entries created",
                "No contradictory interpretations found",
            ],
        ),
        **kwargs,
    )


def production_phase(name: str = "production", **kwargs) -> Phase:
    """Template: Serial production agent(s) create output using KB context."""
    return Phase(
        name=name,
        mode=ExecutionMode.SERIAL,
        gate=QualityGate(
            name="production_check",
            checks=[
                "Output artifacts produced",
                "KB terms applied consistently",
                "No unresolved markers remaining",
            ],
        ),
        **kwargs,
    )


def review_phase(name: str = "review", num_lenses: int = 4, **kwargs) -> Phase:
    """Template: Parallel review agents examine output from multiple perspectives."""
    lenses = [
        "fidelity",       # Accuracy / completeness
        "consistency",    # Internal consistency
        "quality",        # Style / readability / polish
        "external_fact",  # External fact-checking
    ]
    tasks = [
        AgentTask(
            agent_id=f"reviewer_{lens}",
            role=AgentRole.REVIEWER,
            description=f"Review from {lens} perspective",
        )
        for lens in lenses[:num_lenses]
    ]
    return Phase(
        name=name,
        mode=ExecutionMode.PARALLEL,
        tasks=tasks,
        gate=QualityGate(
            name="review_check",
            checks=[f"{lens} review passed" for lens in lenses[:num_lenses]],
        ),
        **kwargs,
    )


def arbiter_phase(name: str = "arbiter", **kwargs) -> Phase:
    """Template: Single arbiter resolves conflicts and finalizes output."""
    return Phase(
        name=name,
        mode=ExecutionMode.SINGLE,
        gate=QualityGate(
            name="final_check",
            checks=[
                "All issues resolved or acknowledged",
                "Knowledge base conflicts resolved",
                "Final artifacts generated",
            ],
        ),
        **kwargs,
    )
