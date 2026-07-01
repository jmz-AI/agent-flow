"""
Shared Knowledge Base — the "brain" all agents read from and write to.

Pattern extracted from production multi-agent translation pipeline:
- Agents read KB before starting work (context injection)
- Agents write discoveries back to KB (knowledge accumulation)
- KB supports incremental refinement and conflict resolution
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field


@dataclass
class KnowledgeEntry:
    """A single entry in the knowledge base."""
    key: str
    value: Any
    source: str           # Which agent contributed this
    confidence: float = 1.0  # 0.0 (uncertain) to 1.0 (confirmed)
    alternatives: List[str] = field(default_factory=list)
    related_keys: List[str] = field(default_factory=list)
    notes: str = ""


class KnowledgeBase:
    """
    Shared state across all agents in a pipeline.

    Features:
    - Read-modify-write with source tracking
    - Conflict detection (same key, different values)
    - Write-back log for retrospective correction
    - Snapshot/restore for checkpointing
    """

    def __init__(self, base_dir: str = "kb"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self._entries: Dict[str, KnowledgeEntry] = {}
        self._write_log: List[dict] = []  # Audit trail

    # ── Read ──

    def get(self, key: str) -> Optional[KnowledgeEntry]:
        return self._entries.get(key)

    def get_value(self, key: str, default=None):
        entry = self._entries.get(key)
        return entry.value if entry else default

    def list_keys(self, prefix: str = "") -> List[str]:
        return [k for k in self._entries if k.startswith(prefix)]

    # ── Write ──

    def set(self, key: str, value: Any, source: str,
            confidence: float = 1.0, alternatives: List[str] = None,
            related_keys: List[str] = None, notes: str = ""):
        """Set a knowledge entry, logging the write."""
        entry = KnowledgeEntry(
            key=key, value=value, source=source,
            confidence=confidence,
            alternatives=alternatives or [],
            related_keys=related_keys or [],
            notes=notes,
        )
        self._entries[key] = entry
        self._write_log.append({
            "action": "set", "key": key, "source": source,
            "value": str(value)[:200],
        })

    def update(self, key: str, value: Any, source: str, notes: str = ""):
        """Update existing entry, preserving old value as alternative."""
        old = self._entries.get(key)
        if old and old.value != value:
            old.alternatives.append(str(old.value))
            old.confidence = max(0.5, old.confidence - 0.1)
            self._write_log.append({
                "action": "update", "key": key, "source": source,
                "old": str(old.value)[:200], "new": str(value)[:200],
            })
        self._entries[key] = KnowledgeEntry(
            key=key, value=value, source=source,
            confidence=1.0,
            alternatives=old.alternatives if old else [],
            notes=notes,
        )

    # ── Conflict Detection ──

    def find_conflicts(self) -> List[dict]:
        """Find entries with conflicting alternatives."""
        conflicts = []
        for key, entry in self._entries.items():
            if len(entry.alternatives) > 1:
                conflicts.append({
                    "key": key,
                    "current": entry.value,
                    "alternatives": entry.alternatives,
                    "sources": [e.get("source", "") for e in self._write_log
                                if e.get("key") == key],
                })
        return conflicts

    # ── Persistence ──

    def dump(self, path: str = "kb_snapshot.json"):
        """Save entire KB to file."""
        data = {
            key: {
                "value": entry.value,
                "source": entry.source,
                "confidence": entry.confidence,
                "alternatives": entry.alternatives,
                "related_keys": entry.related_keys,
                "notes": entry.notes,
            }
            for key, entry in self._entries.items()
        }
        (self.base_dir / path).write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return str(self.base_dir / path)

    def load(self, path: str):
        """Load KB from file."""
        data = json.loads(
            (self.base_dir / path).read_text(encoding="utf-8")
        )
        for key, entry_data in data.items():
            self._entries[key] = KnowledgeEntry(key=key, **entry_data)

    # ── Reporting ──

    def summary(self) -> str:
        """Human-readable KB summary."""
        lines = [
            f"Knowledge Base: {len(self._entries)} entries",
            f"  Write log: {len(self._write_log)} operations",
        ]
        conflicts = self.find_conflicts()
        if conflicts:
            lines.append(f"  Conflicts: {len(conflicts)} unresolved")
            for c in conflicts[:3]:
                lines.append(f"    - {c['key']}: {c['current']} vs {c['alternatives'][:2]}")
        entries_by_source = {}
        for entry in self._entries.values():
            entries_by_source[entry.source] = entries_by_source.get(entry.source, 0) + 1
        for src, count in sorted(entries_by_source.items()):
            lines.append(f"  {src}: {count} entries")
        return "\n".join(lines)
