"""Exercise template rendering through the public runtime interface."""

import pytest

from backend.runtime import TemplateRenderer, TemplateRendererConfig


def test_nested_substitution() -> None:
    """Render supported namespaces and preserve unrelated template expressions."""
    data = {"params": {"load": {"value": 0}}, "correct_answers": {"result": 8}}
    template = "{{ params.load.value }} + {{other.x}} = {{correct_answers.result}}"
    assert TemplateRenderer().render(template, data) == "0 + {{other.x}} = 8"


def test_missing_value_policy() -> None:
    """Keep, remove or report missing variables according to the configuration."""
    token = "{{params.missing}}"
    assert TemplateRenderer().render(token, {}) == token
    renderer = TemplateRenderer(TemplateRendererConfig(keep_unknown=False))
    assert renderer.render(token, {}) == ""
    with pytest.raises(KeyError, match=r"params\.missing"):
        TemplateRenderer(TemplateRendererConfig(strict=True)).render(token, {})


def test_custom_formatter_receives_present_null_values() -> None:
    """Distinguish a present null value from a missing dictionary key."""
    renderer = TemplateRenderer(TemplateRendererConfig(stringify=repr))
    assert renderer.render("{{params.x}}", {"params": {"x": None}}) == "None"
