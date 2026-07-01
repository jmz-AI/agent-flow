"""Tests for agent-flow framework."""

from agent_flow import (
    Pipeline, PipelineConfig, KnowledgeBase,
    Phase,
)
from agent_flow.types import (
    AgentTask, AgentRole, ExecutionMode, QualityGate, PhaseResult,
)
from agent_flow.phase import (
    comprehension_phase, production_phase, review_phase, arbiter_phase,
)


class TestKnowledgeBase:
    def test_set_and_get(self):
        kb = KnowledgeBase()
        kb.set("key1", "value1", source="agent_a")
        assert kb.get_value("key1") == "value1"
        assert kb.get("key1").source == "agent_a"

    def test_update_preserves_alternatives(self):
        kb = KnowledgeBase()
        kb.set("term", "old_value", source="agent_a")
        kb.update("term", "new_value", source="agent_b")
        entry = kb.get("term")
        assert entry.value == "new_value"
        assert "old_value" in entry.alternatives

    def test_find_conflicts(self):
        kb = KnowledgeBase()
        kb.set("x", "a", source="a1")
        kb.update("x", "b", source="a2")
        kb.update("x", "c", source="a3")
        conflicts = kb.find_conflicts()
        assert len(conflicts) == 1
        assert len(conflicts[0]["alternatives"]) > 1

    def test_dump_load(self):
        kb = KnowledgeBase()
        kb.set("k1", "v1", source="s1")
        kb.set("k2", "v2", source="s2")
        path = kb.dump("test.json")
        kb2 = KnowledgeBase()
        kb2.load("test.json")
        assert kb2.get_value("k1") == "v1"
        assert kb2.get_value("k2") == "v2"

    def test_write_log(self):
        kb = KnowledgeBase()
        kb.set("k1", "v1", source="s1")
        kb.update("k1", "v2", source="s2")
        assert len(kb._write_log) == 2


class TestPhase:
    def test_comprehension_phase_template(self):
        phase = comprehension_phase()
        phase.tasks = [
            AgentTask(
                agent_id="c1", role=AgentRole.COMPREHENSION,
                description="Read chapter 1",
            ),
            AgentTask(
                agent_id="c2", role=AgentRole.COMPREHENSION,
                description="Read chapter 2",
            ),
        ]
        assert phase.mode == ExecutionMode.PARALLEL
        assert phase.gate is not None
        assert len(phase.tasks) == 2

    def test_review_phase_num_lenses(self):
        phase = review_phase(num_lenses=3)
        assert len(phase.tasks) == 3
        assert phase.mode == ExecutionMode.PARALLEL

    def test_phase_validate_no_tasks(self):
        phase = Phase(name="empty", mode=ExecutionMode.SINGLE)
        issues = phase.validate()
        assert len(issues) > 0

    def test_phase_validate_single_with_many(self):
        phase = Phase(
            name="single", mode=ExecutionMode.SINGLE,
            tasks=[
                AgentTask(agent_id="a1", role=AgentRole.PRODUCER, description="task1"),
                AgentTask(agent_id="a2", role=AgentRole.PRODUCER, description="task2"),
            ],
        )
        issues = phase.validate()
        assert len(issues) > 0


class TestPipeline:
    def test_empty_pipeline_validation(self):
        config = PipelineConfig(name="test")
        pipeline = Pipeline(config)
        issues = pipeline.validate()
        assert len(issues) > 0

    def test_valid_pipeline(self):
        phase = comprehension_phase()
        phase.tasks = [
            AgentTask(agent_id="a1", role=AgentRole.COMPREHENSION, description="test"),
        ]
        config = PipelineConfig(name="valid", phases=[phase])
        pipeline = Pipeline(config)
        assert len(pipeline.validate()) == 0

    def test_pipeline_run(self):
        phase = comprehension_phase()
        phase.tasks = [
            AgentTask(agent_id="a1", role=AgentRole.COMPREHENSION, description="test"),
        ]
        config = PipelineConfig(name="run_test", phases=[phase])
        pipeline = Pipeline(config)

        def executor(phase, tasks, kb, attempt, gate_context):
            return {"a1": "ok"}

        result = pipeline.run(executor)
        assert result.status == "completed"
        assert result.completed_phases == 1

    def test_pipeline_phase_describe(self):
        phase = comprehension_phase()
        phase.tasks = [
            AgentTask(agent_id="a1", role=AgentRole.COMPREHENSION, description="test"),
        ]
        config = PipelineConfig(name="desc_test", phases=[phase])
        pipeline = Pipeline(config)
        desc = pipeline.describe()
        assert "desc_test" in desc
        assert "comprehension" in desc


class TestFullTopology:
    """Test the complete 4-phase topology end-to-end."""

    def test_full_pipeline(self):
        comprehension = comprehension_phase()
        comprehension.tasks = [
            AgentTask(agent_id=f"c{i}", role=AgentRole.COMPREHENSION,
                      description=f"Read part {i}")
            for i in range(3)
        ]

        production = production_phase()
        production.tasks = [
            AgentTask(agent_id=f"p{i}", role=AgentRole.PRODUCER,
                      description=f"Produce part {i}")
            for i in range(2)
        ]

        review = review_phase(num_lenses=3)

        arbiter = arbiter_phase()
        arbiter.tasks = [
            AgentTask(agent_id="arb", role=AgentRole.ARBITER,
                      description="Finalize output"),
        ]

        config = PipelineConfig(
            name="full_topology",
            phases=[comprehension, production, review, arbiter],
        )
        pipeline = Pipeline(config)

        def executor(phase, tasks, kb, attempt, gate_context):
            outputs = {}
            for task in tasks:
                outputs[task.agent_id] = f"output_{task.agent_id}"
            return outputs

        result = pipeline.run(executor)
        assert result.status == "completed"
        assert result.completed_phases == 4
        assert len(result.phase_results) == 4
