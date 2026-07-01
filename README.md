# Agent Flow — Multi-Agent Orchestration Framework

A lightweight, backend-agnostic framework for orchestrating multi-agent pipelines with shared knowledge base and quality gates. Extracted from a production document translation system that demonstrated the power of structured multi-agent collaboration.

## The Pattern

The framework implements a proven four-phase topology:

```
Phase 1: COMPREHENSION (parallel)
         Agent_1 ─┐
         Agent_2 ─┤ → Merge into shared KB → Quality Gate
         Agent_N ─┘

Phase 2: PRODUCTION (serial)
         Agent_1 → Agent_2 → ... → Agent_N → Quality Gate
         (each sees prior agent output + KB)

Phase 3: REVIEW (parallel, multi-lens)
         Lens_fidelity ─┐
         Lens_consistency┤ → Merge findings → Quality Gate
         Lens_readability┤
         Lens_external   ─┘

Phase 4: ARBITER (single)
         Resolve → Update KB → Final output
```

## Key Concepts

### Shared Knowledge Base
All agents read from and write to a shared KB. This enables:
- **Context injection**: Agents start with accumulated knowledge
- **Write-back**: Discoveries propagate to downstream agents
- **Conflict detection**: Framework identifies contradictory KB entries
- **Retrospective correction**: Earlier outputs can be revised based on later discoveries

### Quality Gates
Each phase has a gate that must pass before advancing. Prevents cascading errors and enables retry.

### Agent Roles
- **Comprehension** — Read, understand, extract (parallel)
- **Producer** — Create output using KB context (serial, builds on prior work)
- **Reviewer** — Multi-lens quality inspection (parallel)
- **Arbiter** — Resolve conflicts, finalize (single)

### Backend-Agnostic
The framework only defines *what* agents do and *how* they coordinate. The *execution* (LLM calls, subprocesses, API calls) is injected via a callback. This means:
- Works with Claude sub-agents, OpenAI function calls, or local scripts
- Same topology works across different LLM backends
- Easy to test with simulated executors

## Installation

```bash
pip install -e .
```

## Usage

### Quick Example

```python
from agent_flow import Pipeline, PipelineConfig
from agent_flow.phase import comprehension_phase
from agent_flow.types import AgentTask, AgentRole

# Define a pipeline
phase = comprehension_phase()
phase.tasks = [
    AgentTask(
        agent_id="reader_1",
        role=AgentRole.COMPREHENSION,
        description="Read and understand document section 1",
        input_artifacts=["input/section1.pdf"],
    ),
    AgentTask(
        agent_id="reader_2",
        role=AgentRole.COMPREHENSION,
        description="Read and understand document section 2",
        input_artifacts=["input/section2.pdf"],
    ),
]

config = PipelineConfig(name="my_pipeline", phases=[phase])
pipeline = Pipeline(config)

# Define agent execution logic
def my_executor(phase, tasks, kb, attempt, gate_context):
    outputs = {}
    for task in tasks:
        # Call your LLM or sub-agent here
        outputs[task.agent_id] = f"Processed: {task.description}"
    return outputs

# Run
result = pipeline.run(my_executor)
print(pipeline.generate_report(result))
```

### Pre-built Templates

```python
from agent_flow.phase import (
    comprehension_phase,  # Parallel reading agents
    production_phase,     # Serial creation agents
    review_phase,         # Parallel multi-lens review
    arbiter_phase,        # Single finalizer
)
```

### Example Pipelines

Three complete example pipelines are included:

1. **Translation Pipeline** (`examples/translation_pipeline.py`)
   — Full 4-phase topology: parallel comprehension → serial translation → 4-lens review → arbiter

2. **Code Review Pipeline** (`examples/code_review_pipeline.py`)
   — 2-phase topology: 4-lens parallel review (security/performance/style/correctness) → arbiter

3. **Content Generation Pipeline** (`examples/content_pipeline.py`)
   — 4-phase topology: outline → serial drafting → 3-lens review → polish

Run any example:
```bash
PYTHONPATH=src python examples/translation_pipeline.py
```

## Why This Matters

In AI application delivery, the difference between a demo and a production system often comes down to orchestration:

| Single Agent | Multi-Agent Pipeline |
|---|---|
| One perspective | Cross-validated output |
| No quality control | Gated checkpoints |
| Linear processing | Parallel + serial mix |
| No knowledge sharing | Accumulating shared KB |
| Hard to trace errors | Per-phase audit trail |

This framework makes it easy to structure AI workflows that need both breadth (parallel comprehension/review) and depth (serial refinement), with quality assurance built into the architecture itself.

## License

MIT
