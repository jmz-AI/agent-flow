"""
Pipeline — the top-level orchestrator that sequences phases.

The Pipeline class coordinates:
1. Phase sequencing (comprehension → production → review → arbiter)
2. Knowledge base lifecycle (init, share between phases, snapshot)
3. Quality gate enforcement (don't advance without passing)
4. Result aggregation and reporting
"""

import json
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from dataclasses import dataclass, field

from .types import PipelineConfig, PhaseResult, ExecutionMode
from .knowledge_base import KnowledgeBase
from .phase import Phase


@dataclass
class PipelineResult:
    """Complete result of a pipeline execution."""
    pipeline_name: str
    status: str = ""                    # "completed", "partial", "failed"
    phase_results: List[PhaseResult] = field(default_factory=list)
    knowledge_base: Optional[KnowledgeBase] = None
    total_phases: int = 0
    completed_phases: int = 0
    failed_phase: Optional[str] = None
    errors: List[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.status == "completed"


class Pipeline:
    """
    Multi-agent pipeline orchestrator.

    Example usage:
        pipeline = Pipeline(PipelineConfig(
            name="document-translation",
            phases=[comprehension, production, review, arbiter],
        ))

        def execute_agents(phase, tasks, kb):
            # Your agent execution logic here
            return {"agent_id": "output data"}

        result = pipeline.run(execute_agents)

    The agent execution pattern this framework enables:

        Phase 1:  COMPREHENSION (parallel)
                  Agent_1 ─┐
                  Agent_2 ─┤ → Merge into KB → Quality Gate
                  Agent_N ─┘

        Phase 2:  PRODUCTION (serial)
                  Agent_1 → Agent_2 → ... → Agent_N → Quality Gate
                  (each sees prior agent output + KB)

        Phase 3:  REVIEW (parallel)
                  Reviewer_fidelity ─┐
                  Reviewer_consistency┤ → Merge issues → Quality Gate
                  Reviewer_quality   ┤
                  Reviewer_facts     ─┘

        Phase 4:  ARBITER (single)
                  Arbiter → Resolve conflicts → Final output

    Key design decisions:
    - KB is shared across ALL phases (agents build on each other's work)
    - Write-back log enables retrospective correction
    - Each phase has independent quality gating
    - Agent executor is injected — framework is backend-agnostic
    """

    def __init__(self, config: PipelineConfig):
        self.config = config
        self.kb = KnowledgeBase(config.knowledge_base_dir)
        self._results: List[PhaseResult] = []

    def validate(self) -> List[str]:
        """Validate entire pipeline configuration."""
        issues = []
        if not self.config.name:
            issues.append("Pipeline name is required")
        if not self.config.phases:
            issues.append("Pipeline has no phases")
        for phase in self.config.phases:
            issues.extend(phase.validate())
        # Check for topology issues
        modes = [p.mode for p in self.config.phases]
        if modes and ExecutionMode.SERIAL in modes and ExecutionMode.PARALLEL in modes:
            # Mixed topology is valid — this is the whole point
            pass
        return issues

    def run(self, agent_executor: Callable, on_phase_start: Callable = None,
            on_phase_end: Callable = None) -> PipelineResult:
        """
        Execute the full pipeline.

        Args:
            agent_executor: Callable(phase, tasks, kb) -> Dict[agent_id, Any]
                The actual agent execution logic. Framework-agnostic.
            on_phase_start: Optional callback(phase) before each phase
            on_phase_end: Optional callback(result) after each phase

        Returns:
            PipelineResult with full execution trace
        """
        result = PipelineResult(
            pipeline_name=self.config.name,
            total_phases=len(self.config.phases),
        )

        for i, phase in enumerate(self.config.phases):
            if on_phase_start:
                on_phase_start(phase)

            # Run phase
            phase_result = self._execute_phase(
                phase, agent_executor, attempt=1
            )
            self._results.append(phase_result)
            result.phase_results.append(phase_result)
            result.completed_phases = i + 1

            if on_phase_end:
                on_phase_end(phase_result)

            # Quality gate check
            if phase.gate and not phase_result.gate_passed:
                retries = 0
                while retries < self.config.max_retries:
                    retries += 1
                    phase_result = self._execute_phase(
                        phase, agent_executor, attempt=retries + 1,
                        gate_context={"issues": phase_result.issues},
                    )
                    self._results[-1] = phase_result
                    result.phase_results[-1] = phase_result
                    if phase_result.gate_passed:
                        break

            if phase_result.status == "failed":
                result.status = "failed"
                result.failed_phase = phase.name
                result.errors.append(
                    f"Phase '{phase.name}' failed: {phase_result.issues}"
                )
                break

        if result.failed_phase is None:
            result.status = "completed"
        elif result.completed_phases > 0:
            result.status = "partial"

        result.knowledge_base = self.kb
        return result

    def _execute_phase(self, phase: Phase, agent_executor: Callable,
                       attempt: int = 1, gate_context: Dict = None) -> PhaseResult:
        """Execute a single phase with all its agents."""
        result = PhaseResult(phase_name=phase.name)

        # Pre-hook
        if phase.pre_hook:
            phase.pre_hook(self.kb)

        # Execute agents based on mode
        try:
            outputs = agent_executor(phase, phase.tasks, self.kb, attempt,
                                     gate_context or {})
            result.agent_outputs = outputs or {}
            result.status = "completed"
        except Exception as e:
            result.status = "failed"
            result.issues.append(str(e))
            return result

        # Post-hook
        if phase.post_hook:
            phase.post_hook(result, self.kb)

        # Evaluate quality gate
        if phase.gate:
            gate_context_full = {
                "phase_outputs": result.agent_outputs,
                "kb": self.kb,
                **(gate_context or {}),
            }
            result.gate_passed = phase.gate.evaluate(gate_context_full)
            if not result.gate_passed:
                result.issues.extend(phase.gate.checks)
                if result.status == "completed":
                    result.status = "partial"

        return result

    def describe(self) -> str:
        """Human-readable pipeline topology."""
        lines = [
            f"Pipeline: {self.config.name}",
            f"  Phases: {len(self.config.phases)}",
            f"  KB: {self.config.knowledge_base_dir}/",
        ]
        for i, phase in enumerate(self.config.phases):
            arrow = "→" if i < len(self.config.phases) - 1 else " "
            lines.append(f"  [{i+1}] {phase.name} ({phase.mode.value}) {arrow}")
            for task in phase.tasks:
                lines.append(f"      {task.agent_id} [{task.role.value}]")
        return "\n".join(lines)

    def generate_report(self, result: PipelineResult) -> str:
        """Generate a comprehensive execution report."""
        lines = [
            f"=== Pipeline Report: {result.pipeline_name} ===",
            f"Status: {result.status}",
            f"Phases: {result.completed_phases}/{result.total_phases} completed",
            "",
        ]

        for i, pr in enumerate(result.phase_results):
            status_icon = "PASS" if pr.gate_passed else "  -"
            lines.append(f"[Phase {i+1}] {pr.phase_name} [{pr.status}] Gate: {status_icon}")
            lines.append(f"  Agents: {len(pr.agent_outputs)}")
            if pr.issues:
                lines.append(f"  Issues: {len(pr.issues)}")
                for issue in pr.issues[:5]:
                    lines.append(f"    - {issue}")
            lines.append("")

        if result.knowledge_base:
            lines.append(result.knowledge_base.summary())

        return "\n".join(lines)
