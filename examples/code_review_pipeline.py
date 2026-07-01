"""
Example: Code Review Pipeline

Same multi-agent topology, applied to code review:
parallel review → arbiter → final report

Demonstrates: framework reuse across domains
"""

from agent_flow import Pipeline, PipelineConfig
from agent_flow.phase import review_phase, arbiter_phase
from agent_flow.types import AgentTask, AgentRole


def build_code_review_pipeline() -> Pipeline:
    """Build a code review pipeline.

    Topology:
        Phase 1: REVIEW (parallel) — 4 review lenses
            Security, Performance, Style/Maintainability, Correctness
        Phase 2: ARBITER (single)
            Resolves conflicting feedback, prioritizes issues, generates report
    """

    config = PipelineConfig(
        name="code-review",
        description="Multi-perspective code review with conflict resolution",
        knowledge_base_dir="kb_review",
    )

    # Phase 1: Four parallel review lenses
    review = review_phase(name="review", num_lenses=4)
    review.tasks = [
        AgentTask(
            agent_id="review_security",
            role=AgentRole.REVIEWER,
            description="Review for security vulnerabilities: injection, auth, data exposure",
            input_artifacts=["src/"],
            output_path="reports/security.md",
        ),
        AgentTask(
            agent_id="review_performance",
            role=AgentRole.REVIEWER,
            description="Review for performance issues: N+1 queries, memory leaks, slow paths",
            input_artifacts=["src/"],
            output_path="reports/performance.md",
        ),
        AgentTask(
            agent_id="review_style",
            role=AgentRole.REVIEWER,
            description="Review for style: naming, structure, documentation, test coverage",
            input_artifacts=["src/"],
            output_path="reports/style.md",
        ),
        AgentTask(
            agent_id="review_correctness",
            role=AgentRole.REVIEWER,
            description="Review for correctness: logic errors, edge cases, type safety",
            input_artifacts=["src/"],
            output_path="reports/correctness.md",
        ),
    ]

    arbiter = arbiter_phase(name="arbiter")
    arbiter.tasks = [
        AgentTask(
            agent_id="arbiter",
            role=AgentRole.ARBITER,
            description="Merge review findings, resolve conflicts, prioritize by severity, generate final report",
            input_artifacts=[
                "reports/security.md",
                "reports/performance.md",
                "reports/style.md",
                "reports/correctness.md",
            ],
            output_path="reports/final_review.md",
            forbidden=[
                "Do not dismiss security issues as low priority",
                "Do not introduce new findings not in review reports",
            ],
        )
    ]

    config.phases = [review, arbiter]
    return Pipeline(config)


def simulate_review_executor(phase, tasks, kb, attempt, gate_context):
    """Simulated code review executor."""
    print(f"  [{phase.name}] reviewing with {len(tasks)} lenses")
    outputs = {}
    for task in tasks:
        findings = {
            "review_security": "No critical vulns, 2 warnings: hardcoded secret, missing CSP",
            "review_performance": "3 issues: N+1 query in loop, missing index, large payload",
            "review_style": "5 style issues: inconsistent naming, missing docstrings",
            "review_correctness": "1 potential bug: null check missing in handler",
            "arbiter": "Final report: 1 critical, 3 high, 7 medium issues. See reports/final_review.md",
        }
        outputs[task.agent_id] = findings.get(task.agent_id, "No findings")
    return outputs


if __name__ == "__main__":
    pipeline = build_code_review_pipeline()
    print(pipeline.describe())
    print("\nRunning pipeline...")
    result = pipeline.run(simulate_review_executor)
    print()
    print(pipeline.generate_report(result))
