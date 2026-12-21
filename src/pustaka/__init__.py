"""Pustaka: a Markdown knowledge base that AI agents build, keep current and read."""

from pathlib import Path

__version__ = "0.3.0"


def skill_dir() -> Path:
    """The Agent Skill folder: bundled in the wheel, or skills/pustaka in a checkout."""
    here = Path(__file__).resolve().parent
    bundled = here / "skill"
    return bundled if bundled.is_dir() else here.parents[1] / "skills" / "pustaka"
