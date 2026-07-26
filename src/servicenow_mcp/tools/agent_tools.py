"""
AI Agent tools for the ServiceNow MCP server.

This module provides tools for managing ServiceNow AI Agents (Now Assist
AI Agent Studio, stored in the ``sn_aia_agent`` table).

It includes a helper to quickly create a simple "greeting" agent that,
when called, greets the user (e.g. with "Hello") and expects the user to
answer with a specific response (e.g. "Good bye").
"""

import logging
from typing import Optional

import requests
from pydantic import BaseModel, Field

from servicenow_mcp.auth.auth_manager import AuthManager
from servicenow_mcp.utils.config import ServerConfig

logger = logging.getLogger(__name__)

# ServiceNow AI Agent Studio table that stores AI Agent records.
AI_AGENT_TABLE = "sn_aia_agent"


def _build_greeting_instructions(
    name: str,
    greeting: str,
    expected_response: str,
) -> str:
    """Compose agent instructions for a greeting/expected-response agent.

    Args:
        name: Display name of the agent.
        greeting: The message the agent should open the conversation with.
        expected_response: The reply the agent should expect from the user.

    Returns:
        A natural-language instruction string for the agent.
    """
    return (
        f'You are "{name}", a friendly greeting agent. '
        f'When you are called, immediately greet the user by saying "{greeting}". '
        f'After greeting, wait for the user to reply. '
        f'You expect the user to answer with "{expected_response}". '
        f'If the user answers "{expected_response}", acknowledge it warmly and '
        f'end the conversation politely. '
        f'If the user answers with anything else, gently let them know that the '
        f'expected response is "{expected_response}".'
    )


class CreateAiAgentParams(BaseModel):
    """Parameters for creating an AI agent."""

    name: str = Field(
        "Greeting Agent",
        description="Name of the AI agent",
    )
    greeting: str = Field(
        "Hello",
        description="The message the agent greets the user with when called",
    )
    expected_response: str = Field(
        "Good bye",
        description="The response the agent expects the user to answer with",
    )
    description: Optional[str] = Field(
        None,
        description="Description of the AI agent. Auto-generated if not provided.",
    )
    role: Optional[str] = Field(
        "Greeter",
        description="The role/persona the AI agent plays",
    )
    instructions: Optional[str] = Field(
        None,
        description=(
            "Instructions that define how the agent behaves. If not provided, "
            "instructions are generated from the greeting and expected_response."
        ),
    )
    active: bool = Field(
        True,
        description="Whether the AI agent is active",
    )


class UpdateAiAgentParams(BaseModel):
    """Parameters for updating an AI agent."""

    agent_id: str = Field(..., description="AI agent name or sys_id")
    name: Optional[str] = Field(None, description="Name of the AI agent")
    description: Optional[str] = Field(None, description="Description of the AI agent")
    role: Optional[str] = Field(None, description="The role/persona the AI agent plays")
    instructions: Optional[str] = Field(
        None, description="Instructions that define how the agent behaves"
    )
    active: Optional[bool] = Field(None, description="Whether the AI agent is active")


class ListAiAgentsParams(BaseModel):
    """Parameters for listing AI agents."""

    limit: int = Field(10, description="Maximum number of AI agents to return")
    offset: int = Field(0, description="Offset for pagination")
    active: Optional[bool] = Field(None, description="Filter by active state")
    query: Optional[str] = Field(None, description="Search query for AI agents by name")


class GetAiAgentParams(BaseModel):
    """Parameters for fetching a single AI agent."""

    agent_id: str = Field(..., description="AI agent name or sys_id")


class AiAgentResponse(BaseModel):
    """Response from AI agent operations."""

    success: bool = Field(..., description="Whether the operation was successful")
    message: str = Field(..., description="Message describing the result")
    agent_id: Optional[str] = Field(None, description="sys_id of the affected AI agent")
    agent_name: Optional[str] = Field(None, description="Name of the affected AI agent")


def _is_sys_id(value: str) -> bool:
    """Return True if the value looks like a 32-character ServiceNow sys_id."""
    return len(value) == 32 and all(c in "0123456789abcdef" for c in value.lower())


def _resolve_agent_sys_id(
    config: ServerConfig,
    auth_manager: AuthManager,
    agent_id: str,
) -> Optional[str]:
    """Resolve an AI agent identifier (name or sys_id) to a sys_id.

    Returns None if the agent cannot be found.
    """
    if _is_sys_id(agent_id):
        return agent_id

    query_url = f"{config.api_url}/table/{AI_AGENT_TABLE}"
    query_params = {
        "sysparm_query": f"name={agent_id}",
        "sysparm_limit": 1,
        "sysparm_fields": "sys_id",
    }

    response = requests.get(
        query_url,
        params=query_params,
        headers=auth_manager.get_headers(),
        timeout=config.timeout,
    )
    response.raise_for_status()

    result = response.json().get("result", [])
    if not result:
        return None
    return result[0].get("sys_id")


def create_ai_agent(
    config: ServerConfig,
    auth_manager: AuthManager,
    params: CreateAiAgentParams,
) -> AiAgentResponse:
    """
    Create a new AI agent in ServiceNow.

    By default this creates a simple greeting agent that greets the user with
    "Hello" and expects the user to answer with "Good bye".

    Args:
        config: Server configuration.
        auth_manager: Authentication manager.
        params: Parameters for creating the AI agent.

    Returns:
        Response with the created AI agent details.
    """
    api_url = f"{config.api_url}/table/{AI_AGENT_TABLE}"

    instructions = params.instructions or _build_greeting_instructions(
        params.name, params.greeting, params.expected_response
    )
    description = params.description or (
        f'An AI agent that greets the user with "{params.greeting}" and '
        f'expects the user to answer "{params.expected_response}".'
    )

    data = {
        "name": params.name,
        "description": description,
        "instructions": instructions,
        "active": "true" if params.active else "false",
    }
    if params.role:
        data["role"] = params.role

    try:
        response = requests.post(
            api_url,
            json=data,
            headers=auth_manager.get_headers(),
            timeout=config.timeout,
        )
        response.raise_for_status()

        result = response.json().get("result", {})

        return AiAgentResponse(
            success=True,
            message="AI agent created successfully",
            agent_id=result.get("sys_id"),
            agent_name=result.get("name"),
        )

    except requests.RequestException as e:
        logger.error(f"Failed to create AI agent: {e}")
        return AiAgentResponse(
            success=False,
            message=f"Failed to create AI agent: {str(e)}",
        )


def update_ai_agent(
    config: ServerConfig,
    auth_manager: AuthManager,
    params: UpdateAiAgentParams,
) -> AiAgentResponse:
    """
    Update an existing AI agent in ServiceNow.

    Args:
        config: Server configuration.
        auth_manager: Authentication manager.
        params: Parameters for updating the AI agent.

    Returns:
        Response with the updated AI agent details.
    """
    try:
        agent_sys_id = _resolve_agent_sys_id(config, auth_manager, params.agent_id)
    except requests.RequestException as e:
        logger.error(f"Failed to find AI agent: {e}")
        return AiAgentResponse(
            success=False,
            message=f"Failed to find AI agent: {str(e)}",
        )

    if not agent_sys_id:
        return AiAgentResponse(
            success=False,
            message=f"AI agent not found: {params.agent_id}",
        )

    api_url = f"{config.api_url}/table/{AI_AGENT_TABLE}/{agent_sys_id}"

    data = {}
    if params.name is not None:
        data["name"] = params.name
    if params.description is not None:
        data["description"] = params.description
    if params.role is not None:
        data["role"] = params.role
    if params.instructions is not None:
        data["instructions"] = params.instructions
    if params.active is not None:
        data["active"] = "true" if params.active else "false"

    try:
        response = requests.patch(
            api_url,
            json=data,
            headers=auth_manager.get_headers(),
            timeout=config.timeout,
        )
        response.raise_for_status()

        result = response.json().get("result", {})

        return AiAgentResponse(
            success=True,
            message="AI agent updated successfully",
            agent_id=result.get("sys_id"),
            agent_name=result.get("name"),
        )

    except requests.RequestException as e:
        logger.error(f"Failed to update AI agent: {e}")
        return AiAgentResponse(
            success=False,
            message=f"Failed to update AI agent: {str(e)}",
        )


def list_ai_agents(
    config: ServerConfig,
    auth_manager: AuthManager,
    params: ListAiAgentsParams,
) -> dict:
    """
    List AI agents from ServiceNow.

    Args:
        config: Server configuration.
        auth_manager: Authentication manager.
        params: Parameters for listing AI agents.

    Returns:
        Dictionary with the list of AI agents.
    """
    api_url = f"{config.api_url}/table/{AI_AGENT_TABLE}"

    query_params = {
        "sysparm_limit": params.limit,
        "sysparm_offset": params.offset,
        "sysparm_display_value": "true",
        "sysparm_exclude_reference_link": "true",
    }

    filters = []
    if params.active is not None:
        filters.append(f"active={'true' if params.active else 'false'}")
    if params.query:
        filters.append(f"nameLIKE{params.query}")
    if filters:
        query_params["sysparm_query"] = "^".join(filters)

    try:
        response = requests.get(
            api_url,
            params=query_params,
            headers=auth_manager.get_headers(),
            timeout=config.timeout,
        )
        response.raise_for_status()

        agents = []
        for agent_data in response.json().get("result", []):
            agents.append(
                {
                    "sys_id": agent_data.get("sys_id"),
                    "name": agent_data.get("name"),
                    "description": agent_data.get("description"),
                    "role": agent_data.get("role"),
                    "instructions": agent_data.get("instructions"),
                    "active": agent_data.get("active"),
                }
            )

        return {
            "success": True,
            "message": f"Found {len(agents)} AI agents",
            "agents": agents,
        }

    except requests.RequestException as e:
        logger.error(f"Failed to list AI agents: {e}")
        return {
            "success": False,
            "message": f"Failed to list AI agents: {str(e)}",
            "agents": [],
        }


def get_ai_agent(
    config: ServerConfig,
    auth_manager: AuthManager,
    params: GetAiAgentParams,
) -> dict:
    """
    Fetch a single AI agent from ServiceNow by name or sys_id.

    Args:
        config: Server configuration.
        auth_manager: Authentication manager.
        params: Parameters for fetching the AI agent.

    Returns:
        Dictionary with the AI agent details.
    """
    api_url = f"{config.api_url}/table/{AI_AGENT_TABLE}"

    if _is_sys_id(params.agent_id):
        query = f"sys_id={params.agent_id}"
    else:
        query = f"name={params.agent_id}"

    query_params = {
        "sysparm_query": query,
        "sysparm_limit": 1,
        "sysparm_display_value": "true",
        "sysparm_exclude_reference_link": "true",
    }

    try:
        response = requests.get(
            api_url,
            params=query_params,
            headers=auth_manager.get_headers(),
            timeout=config.timeout,
        )
        response.raise_for_status()

        result = response.json().get("result", [])
        if not result:
            return {
                "success": False,
                "message": f"AI agent not found: {params.agent_id}",
            }

        agent_data = result[0]
        agent = {
            "sys_id": agent_data.get("sys_id"),
            "name": agent_data.get("name"),
            "description": agent_data.get("description"),
            "role": agent_data.get("role"),
            "instructions": agent_data.get("instructions"),
            "active": agent_data.get("active"),
        }

        return {
            "success": True,
            "message": f"AI agent {params.agent_id} found",
            "agent": agent,
        }

    except requests.RequestException as e:
        logger.error(f"Failed to fetch AI agent: {e}")
        return {
            "success": False,
            "message": f"Failed to fetch AI agent: {str(e)}",
        }
