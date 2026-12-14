"""Shared interfaces at the boundaries of the Atlas Python builders."""

from typing import Protocol


class PageShell(Protocol):
    def __call__(self, title: str, description: str, route: str, body: str,
                 assets: str = '', /) -> str: ...
