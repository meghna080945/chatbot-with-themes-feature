"""
Tests for search_tools.py - CourseSearchTool and CourseOutlineTool
"""
import pytest
from unittest.mock import Mock, MagicMock
from search_tools import CourseSearchTool, CourseOutlineTool, ToolManager
from vector_store import SearchResults


class TestCourseSearchTool:
    """Test suite for CourseSearchTool"""

    @pytest.fixture
    def mock_vector_store(self):
        """Create a mock vector store for testing"""
        store = Mock()
        return store

    @pytest.fixture
    def search_tool(self, mock_vector_store):
        """Create a CourseSearchTool with mock vector store"""
        return CourseSearchTool(mock_vector_store)

    def test_tool_definition(self, search_tool):
        """Test that tool definition is properly structured"""
        definition = search_tool.get_tool_definition()

        assert definition["name"] == "search_course_content"
        assert "description" in definition
        assert "input_schema" in definition
        assert "query" in definition["input_schema"]["properties"]
        assert "course_name" in definition["input_schema"]["properties"]
        assert "lesson_number" in definition["input_schema"]["properties"]
        assert definition["input_schema"]["required"] == ["query"]

    def test_execute_basic_search(self, search_tool, mock_vector_store):
        """Test basic search execution with results"""
        # Setup mock search results
        mock_results = SearchResults(
            documents=["Course content 1", "Course content 2"],
            metadata=[
                {"course_title": "Test Course", "lesson_number": 1},
                {"course_title": "Test Course", "lesson_number": 2}
            ],
            distances=[0.1, 0.2],
            error=None
        )
        mock_vector_store.search.return_value = mock_results
        mock_vector_store.get_lesson_link.return_value = "http://lesson.link"

        # Execute search
        result = search_tool.execute(query="test query")

        # Verify
        assert isinstance(result, str)
        assert "Test Course" in result
        assert "Lesson 1" in result or "Lesson 2" in result
        mock_vector_store.search.assert_called_once_with(
            query="test query",
            course_name=None,
            lesson_number=None
        )

    def test_execute_with_error(self, search_tool, mock_vector_store):
        """Test search execution when vector store returns error"""
        # Setup mock error results
        mock_results = SearchResults(
            documents=[],
            metadata=[],
            distances=[],
            error="Database connection failed"
        )
        mock_vector_store.search.return_value = mock_results

        # Execute search
        result = search_tool.execute(query="test query")

        # Verify error is returned
        assert result == "Database connection failed"

    def test_execute_empty_results(self, search_tool, mock_vector_store):
        """Test search execution with no results"""
        # Setup mock empty results
        mock_results = SearchResults(
            documents=[],
            metadata=[],
            distances=[],
            error=None
        )
        mock_vector_store.search.return_value = mock_results

        # Execute search
        result = search_tool.execute(query="test query")

        # Verify appropriate message
        assert "No relevant content found" in result

    def test_execute_with_course_filter(self, search_tool, mock_vector_store):
        """Test search with course name filter"""
        mock_results = SearchResults(
            documents=["Content"],
            metadata=[{"course_title": "MCP Course", "lesson_number": 1}],
            distances=[0.1],
            error=None
        )
        mock_vector_store.search.return_value = mock_results
        mock_vector_store.get_lesson_link.return_value = None
        mock_vector_store.get_course_link.return_value = "http://course.link"

        result = search_tool.execute(query="test", course_name="MCP")

        mock_vector_store.search.assert_called_once_with(
            query="test",
            course_name="MCP",
            lesson_number=None
        )
        assert "MCP Course" in result

    def test_execute_with_lesson_filter(self, search_tool, mock_vector_store):
        """Test search with lesson number filter"""
        mock_results = SearchResults(
            documents=["Content"],
            metadata=[{"course_title": "Test Course", "lesson_number": 5}],
            distances=[0.1],
            error=None
        )
        mock_vector_store.search.return_value = mock_results
        mock_vector_store.get_lesson_link.return_value = "http://lesson.link"

        result = search_tool.execute(query="test", lesson_number=5)

        mock_vector_store.search.assert_called_once_with(
            query="test",
            course_name=None,
            lesson_number=5
        )
        assert "Lesson 5" in result

    def test_sources_tracking(self, search_tool, mock_vector_store):
        """Test that sources are properly tracked"""
        mock_results = SearchResults(
            documents=["Content"],
            metadata=[{"course_title": "Test Course", "lesson_number": 1}],
            distances=[0.1],
            error=None
        )
        mock_vector_store.search.return_value = mock_results
        mock_vector_store.get_lesson_link.return_value = "http://lesson.link"

        search_tool.execute(query="test")

        # Check that sources were tracked
        assert len(search_tool.last_sources) == 1
        assert search_tool.last_sources[0]["text"] == "Test Course - Lesson 1"
        assert search_tool.last_sources[0]["link"] == "http://lesson.link"


class TestCourseOutlineTool:
    """Test suite for CourseOutlineTool"""

    @pytest.fixture
    def mock_vector_store(self):
        """Create a mock vector store for testing"""
        store = Mock()
        return store

    @pytest.fixture
    def outline_tool(self, mock_vector_store):
        """Create a CourseOutlineTool with mock vector store"""
        return CourseOutlineTool(mock_vector_store)

    def test_tool_definition(self, outline_tool):
        """Test that tool definition is properly structured"""
        definition = outline_tool.get_tool_definition()

        assert definition["name"] == "get_course_outline"
        assert "description" in definition
        assert "input_schema" in definition
        assert "course_name" in definition["input_schema"]["properties"]
        assert definition["input_schema"]["required"] == ["course_name"]

    def test_execute_valid_course(self, outline_tool, mock_vector_store):
        """Test outline retrieval for valid course"""
        import json

        # Setup mocks
        mock_vector_store._resolve_course_name.return_value = "MCP Course"

        lessons_data = [
            {"lesson_number": 1, "lesson_title": "Introduction"},
            {"lesson_number": 2, "lesson_title": "Advanced Topics"}
        ]

        mock_catalog = Mock()
        mock_catalog.get.return_value = {
            'metadatas': [{
                'title': 'MCP Course',
                'course_link': 'http://mcp.link',
                'instructor': 'John Doe',
                'lessons_json': json.dumps(lessons_data)
            }]
        }
        mock_vector_store.course_catalog = mock_catalog

        result = outline_tool.execute(course_name="MCP")

        # Verify result contains expected information
        assert "MCP Course" in result
        assert "http://mcp.link" in result
        assert "John Doe" in result
        assert "1. Introduction" in result
        assert "2. Advanced Topics" in result

    def test_execute_course_not_found(self, outline_tool, mock_vector_store):
        """Test outline retrieval when course doesn't exist"""
        mock_vector_store._resolve_course_name.return_value = None

        result = outline_tool.execute(course_name="Nonexistent")

        assert "No course found matching 'Nonexistent'" in result

    def test_execute_no_metadata(self, outline_tool, mock_vector_store):
        """Test outline retrieval when metadata is missing"""
        mock_vector_store._resolve_course_name.return_value = "Test Course"

        mock_catalog = Mock()
        mock_catalog.get.return_value = {'metadatas': []}
        mock_vector_store.course_catalog = mock_catalog

        result = outline_tool.execute(course_name="Test")

        assert "No metadata found" in result


class TestToolManager:
    """Test suite for ToolManager"""

    @pytest.fixture
    def tool_manager(self):
        """Create a ToolManager instance"""
        return ToolManager()

    @pytest.fixture
    def mock_tool(self):
        """Create a mock tool"""
        tool = Mock()
        tool.get_tool_definition.return_value = {
            "name": "test_tool",
            "description": "A test tool"
        }
        tool.execute.return_value = "test result"
        return tool

    def test_register_tool(self, tool_manager, mock_tool):
        """Test tool registration"""
        tool_manager.register_tool(mock_tool)

        assert "test_tool" in tool_manager.tools
        assert tool_manager.tools["test_tool"] == mock_tool

    def test_get_tool_definitions(self, tool_manager, mock_tool):
        """Test getting all tool definitions"""
        tool_manager.register_tool(mock_tool)

        definitions = tool_manager.get_tool_definitions()

        assert len(definitions) == 1
        assert definitions[0]["name"] == "test_tool"

    def test_execute_tool(self, tool_manager, mock_tool):
        """Test executing a registered tool"""
        tool_manager.register_tool(mock_tool)

        result = tool_manager.execute_tool("test_tool", param1="value1")

        assert result == "test result"
        mock_tool.execute.assert_called_once_with(param1="value1")

    def test_execute_unknown_tool(self, tool_manager):
        """Test executing a tool that doesn't exist"""
        result = tool_manager.execute_tool("unknown_tool")

        assert "Tool 'unknown_tool' not found" in result

    def test_get_last_sources(self, tool_manager):
        """Test getting last sources from tools"""
        mock_tool = Mock()
        mock_tool.get_tool_definition.return_value = {"name": "test"}
        mock_tool.last_sources = [{"text": "source1", "link": "link1"}]

        tool_manager.register_tool(mock_tool)
        sources = tool_manager.get_last_sources()

        assert len(sources) == 1
        assert sources[0]["text"] == "source1"

    def test_reset_sources(self, tool_manager):
        """Test resetting sources from all tools"""
        mock_tool = Mock()
        mock_tool.get_tool_definition.return_value = {"name": "test"}
        mock_tool.last_sources = [{"text": "source1"}]

        tool_manager.register_tool(mock_tool)
        tool_manager.reset_sources()

        assert mock_tool.last_sources == []


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
