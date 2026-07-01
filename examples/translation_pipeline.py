"""
Example: Document Translation Pipeline

The original use case this framework was extracted from:
philosophy/academic document translation with multi-agent topology.

Demonstrates: parallel comprehension → serial translation → parallel review → arbiter
"""

from agent_flow import Pipeline, KnowledgeBase, PipelineConfig
from agent_flow.phase import (
    comprehension_phase,
    production_phase,
    review_phase,
    arbiter_phase,
)
from agent_flow.types import AgentTask, AgentRole


def build_translation_pipeline() -> Pipeline:
    """Build a document translation pipeline.

    Topology:
        Phase 1: COMPREHENSION (parallel) — N chapters, N comprehension agents
            Each reads a chapter, extracts: thesis, terminology, difficulties
        Phase 2: PRODUCTION (serial) — 1 chapter at a time, 1 translation agent
            Reads KB for terminology, translates, writes back term discoveries
        Phase 3: REVIEW (parallel) — 4 lenses simultaneously
            Fidelity, Consistency, Readability, External fact-checking
        Phase 4: ARBITER (single)
            Resolves review issues, updates KB, finalizes translation
    """

    config = PipelineConfig(
        name="document-translation",
        description="Academic document translation with multi-agent quality assurance",
        knowledge_base_dir="kb_translation",
    )

    # Phase 1: Comprehension agents (parallel per chapter)
    comprehension = comprehension_phase(name="comprehension")
    comprehension.tasks = [
        AgentTask(
            agent_id=f"comprehend_ch{i}",
            role=AgentRole.COMPREHENSION,
            description=f"Read chapter {i}, understand content, extract key terms and arguments",
            input_artifacts=[f"input/chapter_{i}.pdf"],
            output_path=f"kb/chapter_{i}_notes.md",
            forbidden=["Do not translate yet", "Do not modify source files"],
            metadata={"chapter": i, "pages": f"{i*20}-{i*20+19}"},
        )
        for i in range(1, 4)  # 3 chapters
    ]

    # Phase 2: Translation agents (serial, each builds on prior)
    production = production_phase(name="translation")
    production.tasks = [
        AgentTask(
            agent_id="translate",
            role=AgentRole.PRODUCER,
            description="Translate current chapter using KB terminology. Write back new term discoveries.",
            input_artifacts=[
                "kb/terminology_spectrum.md",
                "kb/style_profile.md",
            ],
            output_path="output/chapter_{n}_draft.md",
            forbidden=[
                "Do not skip terms in terminology spectrum",
                "Do not leave {?} markers unresolved",
            ],
            metadata={"serial_index": i, "total_chapters": 3},
        )
        for i in range(1, 4)
    ]

    # Phase 3: Review agents (parallel, 4 lenses)
    review = review_phase(name="review", num_lenses=4)
    review.tasks[0].description = "Check translation fidelity: accuracy, completeness, no omissions"
    review.tasks[1].description = "Check consistency: terminology uniformity, cross-chapter alignment"
    review.tasks[2].description = "Check readability: natural Chinese expression, academic style"
    review.tasks[3].description = "Check external facts: verify terminology against academic references"

    # Phase 4: Arbiter
    arbiter = arbiter_phase(name="arbiter")
    arbiter.tasks = [
        AgentTask(
            agent_id="arbiter",
            role=AgentRole.ARBITER,
            description="Resolve all review issues, update KB, finalize translation",
            input_artifacts=[
                "kb/terminology_spectrum.md",
                "output/review_issues.md",
            ],
            output_path="output/final_translation.md",
            forbidden=[
                "Do not introduce new changes without review",
                "Do not override confirmed terminology",
            ],
        )
    ]

    config.phases = [comprehension, production, review, arbiter]
    return Pipeline(config)


def simulate_agent_executor(phase, tasks, kb, attempt, gate_context):
    """Simulated executor — in production, this would call LLM sub-agents."""
    print(f"  [{phase.name}] executing {len(tasks)} agents in {phase.mode.value} mode")
    outputs = {}
    for task in tasks:
        outputs[task.agent_id] = f"simulated output from {task.agent_id}"
        if task.role == AgentRole.COMPREHENSION:
            kb.set(f"term_from_{task.agent_id}", f"concept_{task.agent_id}",
                   source=task.agent_id)
    return outputs


if __name__ == "__main__":
    pipeline = build_translation_pipeline()
    print(pipeline.describe())
    print("\nRunning pipeline...")
    result = pipeline.run(simulate_agent_executor)
    print()
    print(pipeline.generate_report(result))
