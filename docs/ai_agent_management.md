# AI Agent Management

This document describes the AI Agent management functionality provided by the ServiceNow MCP server.

## Overview

The AI Agent module lets LLMs create and manage ServiceNow AI Agents (Now Assist
**AI Agent Studio**, stored in the `sn_aia_agent` table) through the Model Context
Protocol (MCP).

A common use case — and the default behavior of `create_ai_agent` — is a simple
**greeting agent**: when the agent is called it greets the user (e.g. with
"Hello") and expects the user to answer with a specific response (e.g.
"Good bye"). The greeting and expected response are woven into the agent's
instructions so the agent knows how to open the conversation and what reply to
wait for.

These tools are available in the `ai_agent_builder` and `full` tool packages.

## Tools

### Create AI Agent

Creates a new AI agent in ServiceNow. By default it creates a greeting agent that
greets the user with "Hello" and expects the user to answer with "Good bye".

**Tool Name:** `create_ai_agent`

**Parameters:**
- `name` (string, default: `"Greeting Agent"`): Name of the AI agent
- `greeting` (string, default: `"Hello"`): The message the agent greets the user with when called
- `expected_response` (string, default: `"Good bye"`): The response the agent expects the user to answer with
- `description` (string, optional): Description of the AI agent. Auto-generated from the greeting/expected response if not provided.
- `role` (string, default: `"Greeter"`): The role/persona the AI agent plays
- `instructions` (string, optional): Instructions that define how the agent behaves. If not provided, instructions are generated automatically from `greeting` and `expected_response`.
- `active` (boolean, default: `true`): Whether the AI agent is active

**Example — default greeting agent:**
```python
result = await mcp.use_tool("servicenow", "create_ai_agent", {})

print(f"AI agent created: {result.agent_name} ({result.agent_id})")
```

**Example — custom greeting agent:**
```python
result = await mcp.use_tool("servicenow", "create_ai_agent", {
    "name": "Doorman",
    "greeting": "Hi there",
    "expected_response": "See ya"
})

print(f"AI agent created: {result.success}")
```

### Update AI Agent

Updates an existing AI agent in ServiceNow.

**Tool Name:** `update_ai_agent`

**Parameters:**
- `agent_id` (string, required): AI agent name or sys_id
- `name` (string, optional): Name of the AI agent
- `description` (string, optional): Description of the AI agent
- `role` (string, optional): The role/persona the AI agent plays
- `instructions` (string, optional): Instructions that define how the agent behaves
- `active` (boolean, optional): Whether the AI agent is active

**Example:**
```python
result = await mcp.use_tool("servicenow", "update_ai_agent", {
    "agent_id": "Greeting Agent",
    "active": False
})

print(f"AI agent updated: {result.success}")
```

### List AI Agents

Lists AI agents from ServiceNow.

**Tool Name:** `list_ai_agents`

**Parameters:**
- `limit` (int, default: 10): Maximum number of AI agents to return
- `offset` (int, default: 0): Offset for pagination
- `active` (boolean, optional): Filter by active state
- `query` (string, optional): Search query for AI agents by name

**Example:**
```python
result = await mcp.use_tool("servicenow", "list_ai_agents", {
    "limit": 5,
    "active": True
})

for agent in result["agents"]:
    print(f"{agent['name']}: {agent['description']}")
```

### Get AI Agent

Retrieves a specific AI agent from ServiceNow by name or sys_id.

**Tool Name:** `get_ai_agent`

**Parameters:**
- `agent_id` (string, required): AI agent name or sys_id

**Example:**
```python
result = await mcp.use_tool("servicenow", "get_ai_agent", {
    "agent_id": "Greeting Agent"
})

agent = result["agent"]
print(f"Instructions: {agent['instructions']}")
```

## Notes

- AI Agents are stored in the `sn_aia_agent` table, which is part of the
  ServiceNow **Now Assist AI Agent Studio**. Make sure the relevant plugin is
  activated and that the authenticated user has permission to read/write that
  table.
- The greeting and expected response are embedded into the agent's
  `instructions`. To change the conversation script after creation, update the
  `instructions` field via `update_ai_agent`.

## Testing

Unit tests for the AI Agent tools live in `tests/test_agent_tools.py`:

```bash
python -m unittest tests.test_agent_tools
```

Make sure to set the required environment variables in your `.env` file:

```
SERVICENOW_INSTANCE_URL=https://your-instance.service-now.com
SERVICENOW_USERNAME=your-username
SERVICENOW_PASSWORD=your-password
SERVICENOW_AUTH_TYPE=basic
```
