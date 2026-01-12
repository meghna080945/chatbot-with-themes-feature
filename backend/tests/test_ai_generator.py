"""
Tests for ai_generator.py - AI Generator with tool calling
"""
import pytest
from unittest.mock import Mock, MagicMock, patch
from ai_generator import AIGenerator


class TestAIGenerator:
    """Test suite for AIGenerator"""

    @pytest.fixture
    def mock_anthropic_client(self):
        """Create a mock Anthropic client"""
        with patch('ai_generator.anthropic.Anthropic') as mock_anthropic:
            client = Mock()
            mock_anthropic.return_value = client
            yield client

    @pytest.fixture
    def ai_generator(self, mock_anthropic_client):
        """Create an AIGenerator with mock client"""
        return AIGenerator(api_key="test_key", model="claude-sonnet-4-20250514")

    def test_initialization(self, ai_generator):
        """Test AI generator initialization"""
        assert ai_generator.model == "claude-sonnet-4-20250514"
        assert ai_generator.base_params["model"] == "claude-sonnet-4-20250514"
        assert ai_generator.base_params["temperature"] == 0
        assert ai_generator.base_params["max_tokens"] == 800

    def test_system_prompt_includes_tools(self, ai_generator):
        """Test that system prompt mentions both tools"""
        system_prompt = ai_generator.SYSTEM_PROMPT

        assert "search_course_content" in system_prompt
        assert "get_course_outline" in system_prompt
        assert "Tool Usage" in system_prompt or "tool" in system_prompt.lower()

    def test_generate_response_without_tools(self, mock_anthropic_client, ai_generator):
        """Test generating response without tool calls"""
        # Setup mock response
        mock_response = Mock()
        mock_response.stop_reason = "end_turn"
        mock_response.content = [Mock(text="This is a general knowledge answer")]

        mock_anthropic_client.messages.create.return_value = mock_response

        # Generate response
        result = ai_generator.generate_response(
            query="What is AI?",
            conversation_history=None,
            tools=None,
            tool_manager=None
        )

        # Verify
        assert result == "This is a general knowledge answer"
        mock_anthropic_client.messages.create.assert_called_once()

        # Check that tools were not included in the call
        call_args = mock_anthropic_client.messages.create.call_args
        assert "tools" not in call_args[1] or call_args[1].get("tools") is None

    def test_generate_response_with_tools_available(self, mock_anthropic_client, ai_generator):
        """Test that tools are included when available"""
        # Setup mock response (no tool use in this test)
        mock_response = Mock()
        mock_response.stop_reason = "end_turn"
        mock_response.content = [Mock(text="Direct answer")]

        mock_anthropic_client.messages.create.return_value = mock_response

        # Create mock tools
        tools = [
            {"name": "search_course_content", "description": "Search courses"},
            {"name": "get_course_outline", "description": "Get outline"}
        ]

        # Generate response
        result = ai_generator.generate_response(
            query="Tell me about MCP",
            conversation_history=None,
            tools=tools,
            tool_manager=Mock()
        )

        # Verify tools were passed to API
        call_args = mock_anthropic_client.messages.create.call_args
        assert call_args[1]["tools"] == tools
        assert call_args[1]["tool_choice"] == {"type": "auto"}

    def test_generate_response_with_tool_call(self, mock_anthropic_client, ai_generator):
        """Test handling when AI decides to use a tool"""
        # Setup mock tool use response
        mock_tool_block = Mock()
        mock_tool_block.type = "tool_use"
        mock_tool_block.id = "tool_123"
        mock_tool_block.name = "search_course_content"
        mock_tool_block.input = {"query": "MCP lessons"}

        mock_initial_response = Mock()
        mock_initial_response.stop_reason = "tool_use"
        mock_initial_response.content = [mock_tool_block]

        # Setup mock final response after tool execution
        mock_final_response = Mock()
        mock_final_response.content = [Mock(text="Here are the search results...")]

        # Configure mock to return different responses
        mock_anthropic_client.messages.create.side_effect = [
            mock_initial_response,
            mock_final_response
        ]

        # Create mock tool manager
        mock_tool_manager = Mock()
        mock_tool_manager.execute_tool.return_value = "Search results: ..."

        # Create mock tools
        tools = [{"name": "search_course_content", "description": "Search courses"}]

        # Generate response
        result = ai_generator.generate_response(
            query="What are the MCP lessons?",
            conversation_history=None,
            tools=tools,
            tool_manager=mock_tool_manager
        )

        # Verify tool was executed
        mock_tool_manager.execute_tool.assert_called_once_with(
            "search_course_content",
            query="MCP lessons"
        )

        # Verify final response was returned
        assert result == "Here are the search results..."

        # Verify two API calls were made (initial + follow-up)
        assert mock_anthropic_client.messages.create.call_count == 2

    def test_generate_response_with_conversation_history(self, mock_anthropic_client, ai_generator):
        """Test that conversation history is included in system prompt"""
        mock_response = Mock()
        mock_response.stop_reason = "end_turn"
        mock_response.content = [Mock(text="Response with context")]

        mock_anthropic_client.messages.create.return_value = mock_response

        history = "User: Previous question\nAssistant: Previous answer"

        result = ai_generator.generate_response(
            query="Follow-up question",
            conversation_history=history,
            tools=None,
            tool_manager=None
        )

        # Verify history was included in system prompt
        call_args = mock_anthropic_client.messages.create.call_args
        system_content = call_args[1]["system"]
        assert "Previous conversation" in system_content
        assert history in system_content

    def test_handle_tool_execution_multiple_tools(self, mock_anthropic_client, ai_generator):
        """Test handling multiple tool calls in one response"""
        # Setup mock tool blocks
        mock_tool_1 = Mock()
        mock_tool_1.type = "tool_use"
        mock_tool_1.id = "tool_1"
        mock_tool_1.name = "search_course_content"
        mock_tool_1.input = {"query": "test1"}

        mock_tool_2 = Mock()
        mock_tool_2.type = "tool_use"
        mock_tool_2.id = "tool_2"
        mock_tool_2.name = "get_course_outline"
        mock_tool_2.input = {"course_name": "MCP"}

        mock_initial_response = Mock()
        mock_initial_response.stop_reason = "tool_use"
        mock_initial_response.content = [mock_tool_1, mock_tool_2]

        mock_final_response = Mock()
        mock_final_response.content = [Mock(text="Combined results")]

        mock_anthropic_client.messages.create.side_effect = [
            mock_initial_response,
            mock_final_response
        ]

        # Create mock tool manager
        mock_tool_manager = Mock()
        mock_tool_manager.execute_tool.side_effect = ["Result 1", "Result 2"]

        tools = [
            {"name": "search_course_content", "description": "Search"},
            {"name": "get_course_outline", "description": "Outline"}
        ]

        result = ai_generator.generate_response(
            query="Test query",
            conversation_history=None,
            tools=tools,
            tool_manager=mock_tool_manager
        )

        # Verify both tools were executed
        assert mock_tool_manager.execute_tool.call_count == 2
        assert result == "Combined results"

    def test_tool_execution_with_error(self, mock_anthropic_client, ai_generator):
        """Test handling when tool execution returns an error"""
        mock_tool_block = Mock()
        mock_tool_block.type = "tool_use"
        mock_tool_block.id = "tool_123"
        mock_tool_block.name = "search_course_content"
        mock_tool_block.input = {"query": "test"}

        mock_initial_response = Mock()
        mock_initial_response.stop_reason = "tool_use"
        mock_initial_response.content = [mock_tool_block]

        mock_final_response = Mock()
        mock_final_response.content = [Mock(text="Error occurred but handled")]

        mock_anthropic_client.messages.create.side_effect = [
            mock_initial_response,
            mock_final_response
        ]

        # Tool manager returns error message
        mock_tool_manager = Mock()
        mock_tool_manager.execute_tool.return_value = "Database connection failed"

        tools = [{"name": "search_course_content", "description": "Search"}]

        result = ai_generator.generate_response(
            query="Test query",
            conversation_history=None,
            tools=tools,
            tool_manager=mock_tool_manager
        )

        # Verify error was passed to AI for handling
        assert mock_anthropic_client.messages.create.call_count == 2

        # Check that tool result (error message) was sent back to API
        second_call_args = mock_anthropic_client.messages.create.call_args_list[1]
        messages = second_call_args[1]["messages"]

        # Find the tool result message
        tool_result_message = [m for m in messages if m["role"] == "user"][-1]
        assert any("Database connection failed" in str(content) for content in tool_result_message["content"])


class TestSequentialToolCalling:
    """Test suite for sequential tool calling (2 rounds)"""

    @pytest.fixture
    def mock_anthropic_client(self):
        """Create a mock Anthropic client"""
        with patch('ai_generator.anthropic.Anthropic') as mock_anthropic:
            client = Mock()
            mock_anthropic.return_value = client
            yield client

    @pytest.fixture
    def ai_generator(self, mock_anthropic_client):
        """Create an AIGenerator with mock client"""
        return AIGenerator(api_key="test_key", model="claude-sonnet-4-20250514")

    def test_two_sequential_tool_calls(self, mock_anthropic_client, ai_generator):
        """Test comparison query using two sequential tool calls"""
        # Round 1: Claude requests first tool
        round1_tool = Mock()
        round1_tool.type = "tool_use"
        round1_tool.id = "tool_1"
        round1_tool.name = "search_course_content"
        round1_tool.input = {"query": "MCP lesson 3", "lesson_number": 3}

        round1_response = Mock()
        round1_response.stop_reason = "tool_use"
        round1_response.content = [round1_tool]

        # Round 2: Claude requests second tool
        round2_tool = Mock()
        round2_tool.type = "tool_use"
        round2_tool.id = "tool_2"
        round2_tool.name = "search_course_content"
        round2_tool.input = {"query": "Advanced Retrieval lesson 5", "lesson_number": 5}

        round2_response = Mock()
        round2_response.stop_reason = "tool_use"
        round2_response.content = [round2_tool]

        # Final: Claude returns synthesized answer
        final_response = Mock()
        final_response.stop_reason = "end_turn"
        final_response.content = [Mock(text="Here's a comparison of both lessons...")]

        mock_anthropic_client.messages.create.side_effect = [
            round1_response,
            round2_response,
            final_response
        ]

        # Mock tool manager
        mock_tool_manager = Mock()
        mock_tool_manager.execute_tool.side_effect = [
            "MCP lesson 3 content...",
            "Advanced Retrieval lesson 5 content..."
        ]

        tools = [{"name": "search_course_content", "description": "Search"}]

        # Execute query
        result = ai_generator.generate_response(
            query="Compare MCP lesson 3 with Advanced Retrieval lesson 5",
            conversation_history=None,
            tools=tools,
            tool_manager=mock_tool_manager
        )

        # Verify 3 API calls (2 rounds + final synthesis)
        assert mock_anthropic_client.messages.create.call_count == 3

        # Verify 2 tool executions
        assert mock_tool_manager.execute_tool.call_count == 2

        # Verify final answer
        assert result == "Here's a comparison of both lessons..."

    def test_max_rounds_exhausted_forces_synthesis(self, mock_anthropic_client, ai_generator):
        """Test that after 2 rounds, final call forces synthesis without tools"""
        # Round 1 & 2: Claude keeps requesting tools
        tool_response = Mock()
        tool_response.type = "tool_use"
        tool_response.id = "tool_id"
        tool_response.name = "search_course_content"
        tool_response.input = {"query": "test"}

        round1_response = Mock()
        round1_response.stop_reason = "tool_use"
        round1_response.content = [tool_response]

        round2_response = Mock()
        round2_response.stop_reason = "tool_use"
        round2_response.content = [tool_response]

        # Final: Forced to synthesize (no tools available)
        final_response = Mock()
        final_response.stop_reason = "end_turn"
        final_response.content = [Mock(text="Final synthesized answer")]

        mock_anthropic_client.messages.create.side_effect = [
            round1_response,
            round2_response,
            final_response
        ]

        mock_tool_manager = Mock()
        mock_tool_manager.execute_tool.return_value = "Tool result"

        tools = [{"name": "search_course_content", "description": "Search"}]

        result = ai_generator.generate_response(
            query="Test query",
            conversation_history=None,
            tools=tools,
            tool_manager=mock_tool_manager,
            max_rounds=2
        )

        # Verify 3 API calls made
        assert mock_anthropic_client.messages.create.call_count == 3

        # Verify 2 tool executions (max rounds)
        assert mock_tool_manager.execute_tool.call_count == 2

        # Verify final call does NOT have tools parameter
        final_call_args = mock_anthropic_client.messages.create.call_args_list[2]
        assert "tools" not in final_call_args[1]

        assert result == "Final synthesized answer"

    def test_message_accumulation_across_rounds(self, mock_anthropic_client, ai_generator):
        """Test that messages list grows correctly across rounds"""
        # Round 1 tool use
        tool1 = Mock()
        tool1.type = "tool_use"
        tool1.id = "tool_1"
        tool1.name = "search_course_content"
        tool1.input = {"query": "test1"}

        round1_response = Mock()
        round1_response.stop_reason = "tool_use"
        round1_response.content = [tool1]

        # Final response
        final_response = Mock()
        final_response.stop_reason = "end_turn"
        final_response.content = [Mock(text="Answer")]

        mock_anthropic_client.messages.create.side_effect = [
            round1_response,
            final_response
        ]

        mock_tool_manager = Mock()
        mock_tool_manager.execute_tool.return_value = "Tool result 1"

        tools = [{"name": "search_course_content", "description": "Search"}]

        result = ai_generator.generate_response(
            query="Test query",
            conversation_history=None,
            tools=tools,
            tool_manager=mock_tool_manager
        )

        # Verify message structure in second API call
        second_call_args = mock_anthropic_client.messages.create.call_args_list[1]
        messages = second_call_args[1]["messages"]

        # Should have: [user_query, assistant_tool_use, tool_results]
        assert len(messages) == 3
        assert messages[0]["role"] == "user"  # Original query
        assert messages[1]["role"] == "assistant"  # Tool request
        assert messages[2]["role"] == "user"  # Tool results

    def test_single_round_still_works(self, mock_anthropic_client, ai_generator):
        """Test that single-round queries don't regress"""
        # Round 1: Tool use
        tool = Mock()
        tool.type = "tool_use"
        tool.id = "tool_1"
        tool.name = "get_course_outline"
        tool.input = {"course_name": "MCP"}

        round1_response = Mock()
        round1_response.stop_reason = "tool_use"
        round1_response.content = [tool]

        # Claude returns answer after first tool (doesn't need second round)
        final_response = Mock()
        final_response.stop_reason = "end_turn"
        final_response.content = [Mock(text="Course outline: ...")]

        mock_anthropic_client.messages.create.side_effect = [
            round1_response,
            final_response
        ]

        mock_tool_manager = Mock()
        mock_tool_manager.execute_tool.return_value = "Outline data"

        tools = [{"name": "get_course_outline", "description": "Get outline"}]

        result = ai_generator.generate_response(
            query="What is the outline of MCP?",
            conversation_history=None,
            tools=tools,
            tool_manager=mock_tool_manager
        )

        # Should still only make 2 API calls (not 3)
        assert mock_anthropic_client.messages.create.call_count == 2
        assert mock_tool_manager.execute_tool.call_count == 1
        assert result == "Course outline: ..."

    def test_tool_error_in_first_round(self, mock_anthropic_client, ai_generator):
        """Test error handling when first tool call fails"""
        # Round 1: Tool error
        tool = Mock()
        tool.type = "tool_use"
        tool.id = "tool_1"
        tool.name = "search_course_content"
        tool.input = {"query": "test"}

        round1_response = Mock()
        round1_response.stop_reason = "tool_use"
        round1_response.content = [tool]

        # Claude sees error and returns answer
        final_response = Mock()
        final_response.stop_reason = "end_turn"
        final_response.content = [Mock(text="I couldn't find that information")]

        mock_anthropic_client.messages.create.side_effect = [
            round1_response,
            final_response
        ]

        # Tool returns error
        mock_tool_manager = Mock()
        mock_tool_manager.execute_tool.return_value = "Database connection failed"

        tools = [{"name": "search_course_content", "description": "Search"}]

        result = ai_generator.generate_response(
            query="Test query",
            conversation_history=None,
            tools=tools,
            tool_manager=mock_tool_manager
        )

        # Verify error was passed to Claude
        second_call_args = mock_anthropic_client.messages.create.call_args_list[1]
        messages = second_call_args[1]["messages"]

        # Check tool results contain error
        tool_result_msg = messages[2]
        assert "Database connection failed" in str(tool_result_msg["content"])

        assert result == "I couldn't find that information"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
