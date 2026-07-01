"""
Agent Flow — Multi-Agent Orchestration Framework

A lightweight framework for orchestrating multi-agent pipelines with:
- Topology-driven agent coordination (parallel → serial → parallel)
- Shared knowledge base with write-back capability
- Quality gates between pipeline phases
- Pluggable phase definitions for any domain
"""

__version__ = "1.0.0"

from .pipeline import Pipeline
from .knowledge_base import KnowledgeBase
from .phase import Phase
from .types import AgentTask, PipelineConfig, PhaseResult, QualityGate, AgentRole

__all__ = [
    "Pipeline",
    "KnowledgeBase",
    "Phase",
    "AgentTask",
    "PipelineConfig",
    "PhaseResult",
    "QualityGate",
    "AgentRole",
]
