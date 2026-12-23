"""Entry point for `adk web src` / `adk run src/swath`."""

from swath.agents.workflow import build_workflow

root_agent = build_workflow()
