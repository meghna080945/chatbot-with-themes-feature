"""
Tests for rag_system.py - RAG System integration tests
"""
import pytest
from unittest.mock import Mock, MagicMock, patch
from rag_system import RAGSystem
from vector_store import SearchResults


class TestRAGSystem:
    """Integration tests for RAG System"""

    @pytest.fixture
    def mock_config(self):
        """Create a mock configuration"""
        config = Mock()
        config.CHUNK_SIZE = 800
        config.CHUNK_OVERLAP = 100
        config.CHROMA_PATH = "./test_chroma_db"
        config.EMBEDDING_MODEL = "all-MiniLM-L6-v2"
        config.MAX_RESULTS = 5
        config.ANTHROPIC_API_KEY = "test_key"
        config.ANTHROPIC_MODEL = "claude-sonnet-4-20250514"
        config.MAX_HISTORY = 2
        return config

    @pytest.fixture
    def rag_system(self, mock_config):
        """Create a RAG system with mocked dependencies"""
        with patch('rag_system.DocumentProcessor'), \
             patch('rag_system.VectorStore'), \
             patch('rag_system.AIGenerator'), \
             patch('rag_system.SessionManager'), \
             patch('rag_system.CourseSearchTool'), \
             patch('rag_system.CourseOutlineTool'):

            system = RAGSystem(mock_config)
            return system

    def test_initialization(self, rag_system):
        """Test that RAG system initializes all components"""
        assert rag_system.document_processor is not None
        assert rag_system.vector_store is not None
        assert rag_system.ai_generator is not None
        assert rag_system.session_manager is not None
        assert rag_system.tool_manager is not None
        assert rag_system.search_tool is not None
        assert rag_system.outline_tool is not None

    def test_tools_registered(self, rag_system):
        """Test that both tools are registered with tool manager"""
        # Verify register_tool was called twice
        assert rag_system.tool_manager.register_tool.call_count == 2

    def test_query_without_session(self, rag_system):
        """Test query execution without session history"""
        # Setup mocks
        rag_system.session_manager.get_conversation_history.return_value = None
        rag_system.ai_generator.generate_response.return_value = "Test response"
        rag_system.tool_manager.get_last_sources.return_value = []
        rag_system.tool_manager.get_tool_definitions.return_value = [
            {"name": "search_course_content"},
            {"name": "get_course_outline"}
        ]

        # Execute query
        response, sources = rag_system.query("What is MCP?", session_id=None)

        # Verify
        assert response == "Test response"
        assert sources == []

        # Verify AI generator was called with tools
        rag_system.ai_generator.generate_response.assert_called_once()
        call_args = rag_system.ai_generator.generate_response.call_args

        # Check that tools were passed
        assert call_args[1]["tools"] is not None
        assert call_args[1]["tool_manager"] is not None

        # Verify session was not updated (no session_id)
        rag_system.session_manager.add_exchange.assert_not_called()

    def test_query_with_session(self, rag_system):
        """Test query execution with session history"""
        session_id = "test_session_123"

        # Setup mocks
        rag_system.session_manager.get_conversation_history.return_value = "Previous: Hello"
        rag_system.ai_generator.generate_response.return_value = "Response with context"
        rag_system.tool_manager.get_last_sources.return_value = [
            {"text": "Source 1", "link": "http://link1"}
        ]
        rag_system.tool_manager.get_tool_definitions.return_value = []

        # Execute query
        response, sources = rag_system.query("Follow up question", session_id=session_id)

        # Verify
        assert response == "Response with context"
        assert len(sources) == 1

        # Verify history was retrieved and used
        rag_system.session_manager.get_conversation_history.assert_called_once_with(session_id)

        # Verify history was passed to AI generator
        call_args = rag_system.ai_generator.generate_response.call_args
        assert call_args[1]["conversation_history"] == "Previous: Hello"

        # Verify session was updated
        rag_system.session_manager.add_exchange.assert_called_once_with(
            session_id, "Follow up question", "Response with context"
        )

    def test_query_with_sources(self, rag_system):
        """Test that sources are properly retrieved and reset"""
        # Setup mocks
        rag_system.session_manager.get_conversation_history.return_value = None
        rag_system.ai_generator.generate_response.return_value = "Response"
        rag_system.tool_manager.get_last_sources.return_value = [
            {"text": "Course 1 - Lesson 1", "link": "http://link1"},
            {"text": "Course 2 - Lesson 2", "link": "http://link2"}
        ]
        rag_system.tool_manager.get_tool_definitions.return_value = []

        # Execute query
        response, sources = rag_system.query("Test", session_id=None)

        # Verify sources were retrieved
        assert len(sources) == 2
        assert sources[0]["text"] == "Course 1 - Lesson 1"
        assert sources[1]["text"] == "Course 2 - Lesson 2"

        # Verify sources were reset after retrieval
        rag_system.tool_manager.reset_sources.assert_called_once()

    def test_query_prompt_formatting(self, rag_system):
        """Test that query is properly formatted as a prompt"""
        rag_system.session_manager.get_conversation_history.return_value = None
        rag_system.ai_generator.generate_response.return_value = "Response"
        rag_system.tool_manager.get_last_sources.return_value = []
        rag_system.tool_manager.get_tool_definitions.return_value = []

        rag_system.query("What is the MCP course about?", session_id=None)

        # Check that query was formatted as a prompt
        call_args = rag_system.ai_generator.generate_response.call_args
        query_arg = call_args[1]["query"]

        assert "Answer this question about course materials:" in query_arg
        assert "What is the MCP course about?" in query_arg

    def test_get_course_analytics(self, rag_system):
        """Test course analytics retrieval"""
        rag_system.vector_store.get_course_count.return_value = 4
        rag_system.vector_store.get_existing_course_titles.return_value = [
            "Course 1", "Course 2", "Course 3", "Course 4"
        ]

        analytics = rag_system.get_course_analytics()

        assert analytics["total_courses"] == 4
        assert len(analytics["course_titles"]) == 4
        assert "Course 1" in analytics["course_titles"]


class TestRAGSystemContentQuery:
    """Specific tests for content query handling"""

    @pytest.fixture
    def setup_rag_with_real_tools(self, mock_config):
        """Setup RAG system with real tool instances but mocked vector store"""
        with patch('rag_system.DocumentProcessor'), \
             patch('rag_system.AIGenerator'), \
             patch('rag_system.SessionManager'):

            # Create real vector store mock with specific methods
            mock_vector_store = Mock()
            mock_vector_store.search = Mock()

            with patch('rag_system.VectorStore', return_value=mock_vector_store):
                system = RAGSystem(mock_config)
                system.vector_store = mock_vector_store
                return system, mock_vector_store

    def test_content_query_tool_execution(self, setup_rag_with_real_tools):
        """Test that content queries trigger the search tool"""
        rag_system, mock_vector_store = setup_rag_with_real_tools

        # Setup vector store to return results
        mock_results = SearchResults(
            documents=["Lesson content about MCP"],
            metadata=[{"course_title": "MCP Course", "lesson_number": 1}],
            distances=[0.1],
            error=None
        )
        mock_vector_store.search.return_value = mock_results
        mock_vector_store.get_lesson_link.return_value = "http://lesson1"

        # Mock AI generator to use the tool
        def mock_generate_with_tool(query, conversation_history, tools, tool_manager):
            # Simulate AI calling the tool
            if tools and tool_manager:
                result = tool_manager.execute_tool(
                    "search_course_content",
                    query="MCP introduction"
                )
                return f"Based on search: {result}"
            return "Direct answer"

        rag_system.ai_generator.generate_response = mock_generate_with_tool

        # Execute query
        response, sources = rag_system.query("Tell me about MCP", session_id=None)

        # Verify search was called
        mock_vector_store.search.assert_called()

        # Verify response includes search results
        assert "search" in response.lower()

    def test_content_query_with_no_results(self, setup_rag_with_real_tools):
        """Test handling when search returns no results"""
        rag_system, mock_vector_store = setup_rag_with_real_tools

        # Setup vector store to return empty results
        mock_results = SearchResults(
            documents=[],
            metadata=[],
            distances=[],
            error=None
        )
        mock_vector_store.search.return_value = mock_results

        # Test the search tool directly
        result = rag_system.search_tool.execute(query="nonexistent content")

        # Verify appropriate message is returned
        assert "No relevant content found" in result

    def test_content_query_with_error(self, setup_rag_with_real_tools):
        """Test handling when search returns an error"""
        rag_system, mock_vector_store = setup_rag_with_real_tools

        # Setup vector store to return error
        mock_results = SearchResults(
            documents=[],
            metadata=[],
            distances=[],
            error="Database connection failed"
        )
        mock_vector_store.search.return_value = mock_results

        # Test the search tool directly
        result = rag_system.search_tool.execute(query="test query")

        # Verify error is returned
        assert result == "Database connection failed"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
