"""
Diagnostic script to test the live RAG system
Run this to identify where content queries are failing
"""
import sys
sys.path.insert(0, '..')

from config import config
from rag_system import RAGSystem
from vector_store import SearchResults


def test_vector_store_search():
    """Test if vector store search works"""
    print("\n" + "="*60)
    print("TEST 1: Vector Store Search")
    print("="*60)

    try:
        rag = RAGSystem(config)

        # Test direct vector store search
        results = rag.vector_store.search(
            query="What is MCP?",
            course_name=None,
            lesson_number=None
        )

        print(f"✓ Search executed")
        print(f"  - Documents found: {len(results.documents)}")
        print(f"  - Has error: {results.error is not None}")

        if results.error:
            print(f"  - Error message: {results.error}")
            return False

        if results.documents:
            print(f"  - First result preview: {results.documents[0][:100]}...")
            return True
        else:
            print(f"  - No documents returned (empty collection?)")
            return False

    except Exception as e:
        print(f"✗ Search failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_course_search_tool():
    """Test if CourseSearchTool execute works"""
    print("\n" + "="*60)
    print("TEST 2: CourseSearchTool Execute")
    print("="*60)

    try:
        rag = RAGSystem(config)

        # Test the search tool directly
        result = rag.search_tool.execute(
            query="What is MCP?",
            course_name=None,
            lesson_number=None
        )

        print(f"✓ Tool executed")
        print(f"  - Result type: {type(result)}")
        print(f"  - Result length: {len(result)}")
        print(f"  - Result preview: {result[:200]}...")

        # Check for error messages
        if "No relevant content found" in result:
            print(f"  ⚠ Warning: No content found (empty results)")
            return False
        elif "error" in result.lower() or "failed" in result.lower():
            print(f"  ✗ Error detected in result")
            return False
        else:
            print(f"  ✓ Appears to have valid search results")
            return True

    except Exception as e:
        print(f"✗ Tool execution failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_tool_manager():
    """Test if ToolManager can execute the search tool"""
    print("\n" + "="*60)
    print("TEST 3: ToolManager Execute Tool")
    print("="*60)

    try:
        rag = RAGSystem(config)

        # Test tool manager execution
        result = rag.tool_manager.execute_tool(
            "search_course_content",
            query="What is MCP?"
        )

        print(f"✓ Tool manager executed tool")
        print(f"  - Result type: {type(result)}")
        print(f"  - Result preview: {result[:200]}...")

        if "Tool 'search_course_content' not found" in result:
            print(f"  ✗ Tool not registered!")
            return False
        elif "No relevant content found" in result:
            print(f"  ⚠ Warning: Tool works but no content found")
            return False
        else:
            print(f"  ✓ Tool execution successful")
            return True

    except Exception as e:
        print(f"✗ Tool manager execution failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_ai_generator_with_tools():
    """Test if AI generator receives tools correctly"""
    print("\n" + "="*60)
    print("TEST 4: AI Generator Tool Availability")
    print("="*60)

    try:
        rag = RAGSystem(config)

        # Get tool definitions
        tools = rag.tool_manager.get_tool_definitions()

        print(f"✓ Tool definitions retrieved")
        print(f"  - Number of tools: {len(tools)}")

        for tool in tools:
            print(f"  - Tool: {tool.get('name', 'UNNAMED')}")
            print(f"    Description: {tool.get('description', 'NO DESCRIPTION')[:60]}...")

        if len(tools) == 0:
            print(f"  ✗ No tools registered!")
            return False
        elif len(tools) < 2:
            print(f"  ⚠ Warning: Expected 2 tools, found {len(tools)}")
            return False
        else:
            print(f"  ✓ Both tools registered")
            return True

    except Exception as e:
        print(f"✗ Failed to get tool definitions: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_full_query():
    """Test a full query through the RAG system"""
    print("\n" + "="*60)
    print("TEST 5: Full RAG System Query")
    print("="*60)

    try:
        rag = RAGSystem(config)

        # Execute a full query
        print("  - Executing query: 'What is the MCP course about?'")
        response, sources = rag.query(
            "What is the MCP course about?",
            session_id=None
        )

        print(f"✓ Query executed")
        print(f"  - Response type: {type(response)}")
        print(f"  - Response length: {len(response)}")
        print(f"  - Number of sources: {len(sources)}")
        print(f"  - Response preview: {response[:300]}...")

        if "query failed" in response.lower():
            print(f"  ✗ FOUND 'query failed' in response!")
            return False
        elif len(response) < 20:
            print(f"  ⚠ Warning: Response seems too short")
            return False
        else:
            print(f"  ✓ Query appears successful")
            return True

    except Exception as e:
        print(f"✗ Query failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_course_catalog():
    """Test if courses are loaded in the catalog"""
    print("\n" + "="*60)
    print("TEST 6: Course Catalog Check")
    print("="*60)

    try:
        rag = RAGSystem(config)

        # Check course count
        course_count = rag.vector_store.get_course_count()
        course_titles = rag.vector_store.get_existing_course_titles()

        print(f"✓ Course catalog accessed")
        print(f"  - Number of courses: {course_count}")
        print(f"  - Course titles: {course_titles}")

        if course_count == 0:
            print(f"  ✗ NO COURSES LOADED! This is likely the problem!")
            return False
        else:
            print(f"  ✓ Courses are loaded")
            return True

    except Exception as e:
        print(f"✗ Failed to check course catalog: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all diagnostic tests"""
    print("\n" + "="*70)
    print(" RAG SYSTEM DIAGNOSTIC TEST SUITE")
    print("="*70)
    print("\nThis will test each component to identify where queries are failing...")

    results = {}

    # Run all tests
    results['course_catalog'] = test_course_catalog()
    results['vector_store'] = test_vector_store_search()
    results['search_tool'] = test_course_search_tool()
    results['tool_manager'] = test_tool_manager()
    results['ai_generator'] = test_ai_generator_with_tools()
    results['full_query'] = test_full_query()

    # Summary
    print("\n" + "="*70)
    print(" DIAGNOSTIC SUMMARY")
    print("="*70)

    for test_name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{test_name:20s}: {status}")

    # Analysis
    print("\n" + "="*70)
    print(" ANALYSIS")
    print("="*70)

    if not results['course_catalog']:
        print("\n🔴 CRITICAL: No courses loaded in the database!")
        print("   Solution: Check if documents are in the docs/ folder")
        print("   Solution: Restart the server to trigger document loading")

    elif not results['vector_store']:
        print("\n🔴 CRITICAL: Vector store search is failing!")
        print("   This could be a database connection or embedding issue")

    elif not results['search_tool']:
        print("\n🔴 CRITICAL: CourseSearchTool is not working!")
        print("   Check the tool's execute method and vector store integration")

    elif not results['tool_manager']:
        print("\n🔴 CRITICAL: ToolManager cannot execute the tool!")
        print("   Check if tools are properly registered in RAG system")

    elif not results['ai_generator']:
        print("\n🔴 CRITICAL: Tools not properly defined for AI!")
        print("   Check tool definitions and registration")

    elif not results['full_query']:
        print("\n🔴 CRITICAL: Full query pipeline is failing!")
        print("   Could be an issue with AI API key or tool execution flow")

    else:
        print("\n🟢 All tests passed! System appears to be working correctly.")
        print("   If you're still seeing 'query failed', check:")
        print("   - The Anthropic API key in .env")
        print("   - Network connection to Anthropic API")
        print("   - Browser console for frontend errors")

    print("\n" + "="*70)


if __name__ == "__main__":
    main()
