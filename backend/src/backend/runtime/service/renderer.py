"""Render question templates using nested dictionary values."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

DEFAULT_TEMPLATE_PATTERN = (
    r"\{\{\s*((?:params|correct_answers)\.[a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*)*)\s*\}\}"
)


@dataclass
class TemplateRendererConfig:
    """Control matching, missing values and conversion to text."""

    pattern: str = DEFAULT_TEMPLATE_PATTERN
    strict: bool = False
    keep_unknown: bool = True
    stringify: Callable[[Any], str] = str


class TemplateRenderer:
    """Substitute generated values into question and solution templates."""

    def __init__(self, config: TemplateRendererConfig | None = None) -> None:
        """Compile the configured expression once per renderer."""
        self.config = config or TemplateRendererConfig()
        self.regex = re.compile(self.config.pattern)

    def render(self, template: str, data: dict[str, Any]) -> str:
        """Replace supported template expressions using generated data."""

        def replacer(match: re.Match) -> str:
            path: str = match.group(1)  # captured path, e.g. "params.name"
            found, value = self._get_nested(data, path)
            if not found:
                if self.config.strict:
                    raise KeyError(f"Missing template value for path: {path}")
                if self.config.keep_unknown:
                    return match.group(0)
                return ""

            return self.config.stringify(value)

        return self.regex.sub(replacer, template)

    def _get_nested(self, data: dict[str, Any], path: str) -> tuple[bool, Any]:
        """Look up a dotted path and distinguish missing keys from null values."""
        cur: Any = data
        for part in path.split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                return False, None
        return True, cur
