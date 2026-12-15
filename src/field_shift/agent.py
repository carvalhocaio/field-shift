"""Entry point for `adk web src` / `adk run src/field_shift`."""

from field_shift.agents.workflow import build_workflow

root_agent = build_workflow()
