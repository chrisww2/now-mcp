
import unittest
from unittest.mock import MagicMock, patch

from servicenow_mcp.tools.agent_tools import (
    CreateAiAgentParams,
    UpdateAiAgentParams,
    ListAiAgentsParams,
    GetAiAgentParams,
    create_ai_agent,
    update_ai_agent,
    list_ai_agents,
    get_ai_agent,
    _build_greeting_instructions,
)
from servicenow_mcp.utils.config import ServerConfig, AuthConfig, AuthType, BasicAuthConfig
from servicenow_mcp.auth.auth_manager import AuthManager


class TestAgentTools(unittest.TestCase):

    def setUp(self):
        self.auth_config = AuthConfig(
            type=AuthType.BASIC, basic=BasicAuthConfig(username="test", password="test")
        )
        self.config = ServerConfig(
            instance_url="https://dev12345.service-now.com", auth=self.auth_config
        )
        self.auth_manager = MagicMock(spec=AuthManager)
        self.auth_manager.get_headers.return_value = {"Authorization": "Bearer FAKE_TOKEN"}

    def test_build_greeting_instructions(self):
        instructions = _build_greeting_instructions("Greeting Agent", "Hello", "Good bye")
        self.assertIn("Hello", instructions)
        self.assertIn("Good bye", instructions)
        self.assertIn("Greeting Agent", instructions)

    def test_create_ai_agent_defaults(self):
        params = CreateAiAgentParams()
        self.assertEqual(params.name, "Greeting Agent")
        self.assertEqual(params.greeting, "Hello")
        self.assertEqual(params.expected_response, "Good bye")

    @patch("requests.post")
    def test_create_ai_agent_success(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_response.json.return_value = {
            "result": {"sys_id": "abc123", "name": "Greeting Agent"}
        }
        mock_post.return_value = mock_response

        params = CreateAiAgentParams()
        result = create_ai_agent(self.config, self.auth_manager, params)

        self.assertTrue(result.success)
        self.assertEqual(result.agent_id, "abc123")
        self.assertEqual(result.agent_name, "Greeting Agent")

        # Verify the payload composed a greeting/good bye instruction.
        _, kwargs = mock_post.call_args
        sent = kwargs["json"]
        self.assertEqual(sent["name"], "Greeting Agent")
        self.assertIn("Hello", sent["instructions"])
        self.assertIn("Good bye", sent["instructions"])
        self.assertEqual(sent["active"], "true")
        self.assertEqual(sent["role"], "Greeter")

    @patch("requests.post")
    def test_create_ai_agent_custom_greeting(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_response.json.return_value = {"result": {"sys_id": "id1", "name": "Doorman"}}
        mock_post.return_value = mock_response

        params = CreateAiAgentParams(
            name="Doorman", greeting="Hi there", expected_response="See ya"
        )
        result = create_ai_agent(self.config, self.auth_manager, params)

        self.assertTrue(result.success)
        _, kwargs = mock_post.call_args
        sent = kwargs["json"]
        self.assertIn("Hi there", sent["instructions"])
        self.assertIn("See ya", sent["instructions"])

    @patch("requests.post")
    def test_create_ai_agent_uses_explicit_instructions(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_response.json.return_value = {"result": {"sys_id": "id2", "name": "Custom"}}
        mock_post.return_value = mock_response

        params = CreateAiAgentParams(name="Custom", instructions="Do exactly this.")
        create_ai_agent(self.config, self.auth_manager, params)

        _, kwargs = mock_post.call_args
        self.assertEqual(kwargs["json"]["instructions"], "Do exactly this.")

    @patch("requests.patch")
    @patch("requests.get")
    def test_update_ai_agent_by_name(self, mock_get, mock_patch):
        # Resolving name -> sys_id
        get_response = MagicMock()
        get_response.status_code = 200
        get_response.json.return_value = {"result": [{"sys_id": "sysid99"}]}
        mock_get.return_value = get_response

        patch_response = MagicMock()
        patch_response.status_code = 200
        patch_response.json.return_value = {
            "result": {"sys_id": "sysid99", "name": "Greeting Agent"}
        }
        mock_patch.return_value = patch_response

        params = UpdateAiAgentParams(agent_id="Greeting Agent", active=False)
        result = update_ai_agent(self.config, self.auth_manager, params)

        self.assertTrue(result.success)
        self.assertEqual(result.agent_id, "sysid99")
        _, kwargs = mock_patch.call_args
        self.assertEqual(kwargs["json"]["active"], "false")

    @patch("requests.get")
    def test_update_ai_agent_not_found(self, mock_get):
        get_response = MagicMock()
        get_response.status_code = 200
        get_response.json.return_value = {"result": []}
        mock_get.return_value = get_response

        params = UpdateAiAgentParams(agent_id="Nonexistent", active=False)
        result = update_ai_agent(self.config, self.auth_manager, params)

        self.assertFalse(result.success)
        self.assertIn("not found", result.message)

    @patch("requests.get")
    def test_list_ai_agents_success(self, mock_get):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "result": [
                {
                    "sys_id": "a1",
                    "name": "Greeting Agent",
                    "description": "desc",
                    "role": "Greeter",
                    "instructions": "say Hello",
                    "active": "true",
                }
            ]
        }
        mock_get.return_value = mock_response

        result = list_ai_agents(self.config, self.auth_manager, ListAiAgentsParams())

        self.assertTrue(result["success"])
        self.assertEqual(len(result["agents"]), 1)
        self.assertEqual(result["agents"][0]["name"], "Greeting Agent")

    @patch("requests.get")
    def test_get_ai_agent_success(self, mock_get):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "result": [
                {
                    "sys_id": "a1",
                    "name": "Greeting Agent",
                    "description": "desc",
                    "role": "Greeter",
                    "instructions": "say Hello",
                    "active": "true",
                }
            ]
        }
        mock_get.return_value = mock_response

        params = GetAiAgentParams(agent_id="Greeting Agent")
        result = get_ai_agent(self.config, self.auth_manager, params)

        self.assertTrue(result["success"])
        self.assertEqual(result["agent"]["name"], "Greeting Agent")

    @patch("requests.get")
    def test_get_ai_agent_not_found(self, mock_get):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"result": []}
        mock_get.return_value = mock_response

        params = GetAiAgentParams(agent_id="Missing")
        result = get_ai_agent(self.config, self.auth_manager, params)

        self.assertFalse(result["success"])
        self.assertIn("not found", result["message"])


if __name__ == "__main__":
    unittest.main()
