"""
Example: Content Generation Pipeline

Multi-agent content creation: outline → draft → review → polish

Demonstrates: serial production chain with parallel review
"""

from agent_flow import Pipeline, PipelineConfig
from agent_flow.phase import Phase
from agent_flow.types import AgentTask, AgentRole, ExecutionMode, QualityGate


def build_content_pipeline() -> Pipeline:
    """Build a content generation pipeline.

    Topology:
        Phase 1: OUTLINE (single) — Generate article structure
        Phase 2: DRAFT (serial) — Write sections sequentially
        Phase 3: REVIEW (parallel) — Style, Accuracy, Engagement
        Phase 4: POLISH (single) — Final editing pass
    """

    config = PipelineConfig(
        name="content-generation",
        description="Multi-agent content creation with review",
        knowledge_base_dir="kb_content",
    )

    outline = Phase(
        name="outline",
        mode=ExecutionMode.SINGLE,
        tasks=[
            AgentTask(
                agent_id="outliner",
                role=AgentRole.PRODUCER,
                description="Generate article outline with section structure and key points",
                output_path="output/outline.md",
            ),
        ],
        gate=QualityGate(name="outline_check", checks=[
            "Structure has clear progression",
            "All key points covered",
        ]),
    )

    drafting = Phase(
        name="drafting",
        mode=ExecutionMode.SERIAL,
        tasks=[
            AgentTask(
                agent_id="section_writer",
                role=AgentRole.PRODUCER,
                description=f"Write section {i} based on outline and prior sections",
                input_artifacts=["output/outline.md"],
                output_path=f"output/section_{i}.md",
                metadata={"section": i},
            )
            for i in range(1, 4)
        ],
        gate=QualityGate(name="drafting_check", checks=[
            "All sections written",
            "Transitions between sections smooth",
        ]),
    )

    review = Phase(
        name="review",
        mode=ExecutionMode.PARALLEL,
        tasks=[
            AgentTask(agent_id="review_style", role=AgentRole.REVIEWER,
                      description="Review for writing style and tone"),
            AgentTask(agent_id="review_accuracy", role=AgentRole.REVIEWER,
                      description="Review for factual accuracy"),
            AgentTask(agent_id="review_engagement", role=AgentRole.REVIEWER,
                      description="Review for reader engagement and flow"),
        ],
        gate=QualityGate(name="review_check", checks=[
            "Style review passed",
            "Accuracy review passed",
            "Engagement review passed",
        ]),
    )

    polish = Phase(
        name="polish",
        mode=ExecutionMode.SINGLE,
        tasks=[
            AgentTask(
                agent_id="editor",
                role=AgentRole.ARBITER,
                description="Apply all review feedback, polish final draft",
                output_path="output/final.md",
            ),
        ],
        gate=QualityGate(name="polish_check", checks=[
            "All feedback addressed",
            "Final draft ready for publication",
        ]),
    )

    config.phases = [outline, drafting, review, polish]
    return Pipeline(config)


def simulate_content_executor(phase, tasks, kb, attempt, gate_context):
    """Simulated content generation executor."""
    print(f"  [{phase.name}] {len(tasks)} agent(s) in {phase.mode.value} mode")
    outputs = {}
    for task in tasks:
        outputs[task.agent_id] = (
            f"Simulated {task.role.value} output from {task.agent_id}"
            f" (attempt {attempt})"
        )
        if task.role == AgentRole.PRODUCER:
            kb.set(f"content_{task.agent_id}", f"section_content",
                   source=task.agent_id)
    return outputs


if __name__ == "__main__":
    pipeline = build_content_pipeline()
    print(pipeline.describe())
    print("\nRunning pipeline...")
    result = pipeline.run(simulate_content_executor)
    print()
    print(pipeline.generate_report(result))
