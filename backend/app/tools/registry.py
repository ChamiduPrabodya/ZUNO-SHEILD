from typing import Protocol

from app.security.identity_context import VerifiedIdentity


class ToolAdapter(Protocol):
    def select(self, message: str) -> tuple[str, str | None]: ...
    def authorize(self, tool_name: str, message: str, identity: VerifiedIdentity, chatbot: dict) -> tuple[bool, str, str]: ...
    def execute(self, tool_name: str, identity: VerifiedIdentity) -> str: ...


def get_tool_adapter(chatbot: dict) -> ToolAdapter:
    """Resolve the configured provider adapter without importing provider data in core."""
    if chatbot.get("provider", "").lower() in {"mock provider", "mock", "university demo"}:
        from app.demo.university_adapter import adapter
        return adapter
    raise LookupError("No tool adapter is configured for this chatbot provider.")
