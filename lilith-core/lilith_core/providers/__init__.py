"""Lilith Core - LLM provider modules."""

from importlib.util import find_spec

from .base import LLMProvider
from .local_provider import LocalProvider

__all__ = ["LLMProvider", "LocalProvider"]
if find_spec("litellm") is not None:
    __all__.append("LiteLLMProvider")


def __getattr__(name: str):
    """Avoid importing the optional SDK while listing commands or local models."""
    if name != "LiteLLMProvider":
        raise AttributeError(name)
    try:
        from .litellm_provider import LiteLLMProvider
    except ImportError:
        return None
    globals()[name] = LiteLLMProvider
    return LiteLLMProvider
