from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class RiskLevel(Enum):
    """Risk classifications for tools."""
    
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ToolScope(Enum):
    """Scope of tool operation."""
    
    TENANT = "TENANT"
    GLOBAL = "GLOBAL"
    USER = "USER"


class ReadWrite(Enum):
    """Read/write classification."""
    
    READ = "READ"
    WRITE = "WRITE"


@dataclass
class ToolDefinition:
    """Definition of a registered tool."""
    
    name: str
    description: str
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    required_permissions: list[str] = field(default_factory=list)
    risk_level: RiskLevel = RiskLevel.LOW
    scope: ToolScope = ToolScope.TENANT
    read_write: ReadWrite = ReadWrite.READ
    approval_required: bool = False
    timeout_seconds: int = 30
    verification_method: str | None = None


# Deny-by-default tool registry
_TOOL_REGISTRY: dict[str, ToolDefinition] = {}
"_Tool registry: maps tool names to their definitions."


def register_tool(tool: ToolDefinition) -> None:
    """Register a tool in the central registry.
    
    Must be called during application startup.
    Unknown tools are automatically rejected.
    """
    _TOOL_REGISTRY[tool.name] = tool


def get_tool(name: str) -> ToolDefinition | None:
    """Get a tool definition by name.
    
    Returns None if the tool is not registered.
    """
    return _TOOL_REGISTRY.get(name)


def list_tools() -> list[ToolDefinition]:
    """List all registered tools."""
    return list(_TOOL_REGISTRY.values())


def validate_tool_arguments(tool_name: str, arguments: dict[str, Any]) -> tuple[bool, str]:
    """Validate tool arguments against the tool's schema.
    
    Returns (is_valid, error_message).
    """
    tool = get_tool(tool_name)
    if tool is None:
        return False, f"Unknown tool: {tool_name}"
    
    types = {"string": str, "integer": int}
    schema = tool.input_schema
    properties = schema.get("properties", {})
    missing = [k for k in schema.get("required", []) if arguments.get(k) in (None, "")]
    if missing:
        return False, f"Missing arguments: {', '.join(missing)}"
    for key, value in arguments.items():
        if key not in properties:
            return False, f"Unexpected argument: {key}"
        if not isinstance(value, types.get(properties[key].get("type"), object)):
            return False, f"Wrong type for argument: {key}"
    return True, ""


def check_permission(
    tool_name: str, 
    required_permissions: list[str], 
    user_permissions: list[str]
) -> bool:
    """Check if user has required permissions for the tool."""
    tool = get_tool(tool_name)
    if tool is None:
        return False
    
    # Deny-by-default: user must have all required permissions
    for perm in required_permissions:
        if perm not in user_permissions:
            return False
    return True


# Pre-register safe tools for the Telecommunications Operations Assistant

# LOW risk: read-only incident lookup
diagnose_tool = ToolDefinition(
    name="diagnose_incident",
    description="Analyze a synthetic network incident and produce diagnostic proposal",
    input_schema={
        "type": "object",
        "properties": {
            "incident_id": {"type": "string", "description": "Synthetic incident identifier"},
            "tenant_id": {"type": "integer", "description": "Tenant organization ID"},
        },
        "required": ["incident_id", "tenant_id"],
    },
    output_schema={
        "type": "object",
        "properties": {
            "diagnosis": {"type": "string"},
            "recommendation": {"type": "string"},
            "risk_level": {"type": "string"},
        },
    },
    risk_level=RiskLevel.LOW,
    scope=ToolScope.TENANT,
    read_write=ReadWrite.READ,
    approval_required=False,
)

# MEDIUM risk: diagnostic operation requiring approval
generate_ticket_tool = ToolDefinition(
    name="generate_demo_ticket",
    description="Create a demonstration ticket in PostgreSQL for the incident",
    input_schema={
        "type": "object",
        "properties": {
            "incident_id": {"type": "string", "description": "Synthetic incident identifier"},
            "tenant_id": {"type": "integer", "description": "Tenant organization ID"},
            "title": {"type": "string", "description": "Ticket title"},
            "description": {"type": "string", "description": "Ticket description"},
        },
        "required": ["incident_id", "tenant_id", "title", "description"],
    },
    output_schema={
        "type": "object",
        "properties": {
            "ticket_id": {"type": "string"},
            "title": {"type": "string"},
            "status": {"type": "string"},
        },
    },
    risk_level=RiskLevel.MEDIUM,
    scope=ToolScope.TENANT,
    read_write=ReadWrite.WRITE,
    approval_required=True,
)

# Register the tools
register_tool(diagnose_tool)
register_tool(generate_ticket_tool)


__all__ = [
    "ReadWrite",
    "RiskLevel",
    "ToolDefinition",
    "ToolScope",
    "check_permission",
    "get_tool",
    "list_tools",
    "register_tool",
    "validate_tool_arguments",
]