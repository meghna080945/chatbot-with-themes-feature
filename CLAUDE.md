# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A Retrieval-Augmented Generation (RAG) system for querying course materials using ChromaDB for vector storage and Anthropic's Claude API for AI generation. The system uses tool-based architecture where Claude can call a search tool to retrieve relevant course content.

## Running the Application

Start the development server:
```bash
./run.sh
# or manually:
cd backend && uv run uvicorn app:app --reload --port 8000
```

The application serves:
- Web interface at `http://localhost:8000`
- API docs at `http://localhost:8000/docs`

## Environment Setup

Required environment variable in `.env`:
```
ANTHROPIC_API_KEY=your_key_here
```

Dependencies are managed with `uv`:
```bash
uv sync  # Install dependencies
```

## Architecture

### RAG System Flow

1. **Document Ingestion** (startup):
   - Documents from `docs/` folder are parsed by `DocumentProcessor`
   - Course metadata (title, instructor, lessons) extracted and stored in ChromaDB's `course_catalog` collection
   - Content is chunked (800 chars, 100 char overlap) and stored in `course_content` collection
   - Both use semantic embeddings (all-MiniLM-L6-v2)

2. **Query Processing**:
   - User query → `RAGSystem.query()` → `AIGenerator.generate_response()`
   - Claude receives tool definitions via `ToolManager`
   - Claude can call `search_course_content` tool with optional `course_name` and `lesson_number` filters
   - `VectorStore.search()` performs semantic search with fuzzy course name matching
   - Results are formatted with context headers `[Course Title - Lesson N]`
   - Claude synthesizes final answer from search results

3. **Session Management**:
   - Conversation history tracked per session (max 2 exchanges in config)
   - History provided to Claude for context-aware responses

### Key Components

- **app.py**: FastAPI server with `/api/query` and `/api/courses` endpoints. Loads documents on startup.
- **rag_system.py**: Main orchestrator that coordinates DocumentProcessor, VectorStore, AIGenerator, and ToolManager.
- **vector_store.py**: ChromaDB wrapper with two collections:
  - `course_catalog`: Course metadata for fuzzy name matching
  - `course_content`: Chunked content with course/lesson metadata
- **ai_generator.py**: Claude API client with tool execution loop. System prompt instructs Claude to search only for course-specific questions (max 1 search per query).
- **search_tools.py**: Tool abstraction layer. `CourseSearchTool` implements search and tracks sources for UI display.
- **document_processor.py**: Parses course documents with expected format:
  ```
  Course Title: [title]
  Course Link: [url]
  Course Instructor: [name]

  Lesson N: [title]
  Lesson Link: [url]
  [content]
  ```
- **session_manager.py**: Simple in-memory conversation history (not persistent).
- **config.py**: Centralized configuration with defaults (Claude Sonnet 4, chunk size 800, etc.)

### Document Format

Place course documents (PDF/DOCX/TXT) in `docs/` folder. Expected structure:
- Lines 1-3: Course metadata (Title, Link, Instructor)
- Following lines: Lesson markers (`Lesson N: Title`) with optional link, then content

Chunks are prefixed with context: `"Course [title] Lesson [N] content: [chunk]"` to improve retrieval accuracy.

### Tool-Based Search

The system uses Anthropic's tool calling:
- `search_course_content` tool accepts `query`, optional `course_name`, and `lesson_number`
- Course name matching is fuzzy (semantic search on course catalog)
- Tool tracks `last_sources` for UI display
- AI is instructed to use tool only for course-specific questions, not general knowledge

### Frontend

Simple HTML/CSS/JS interface at `frontend/`:
- Displays course statistics from `/api/courses`
- Chat interface sends queries to `/api/query` with session management
- Renders markdown responses using marked.js
- Shows source citations below answers

## Configuration

Key settings in `backend/config.py`:
- `ANTHROPIC_MODEL`: claude-sonnet-4-20250514
- `EMBEDDING_MODEL`: all-MiniLM-L6-v2
- `CHUNK_SIZE`: 800 characters
- `CHUNK_OVERLAP`: 100 characters
- `MAX_RESULTS`: 5 search results
- `MAX_HISTORY`: 2 conversation exchanges

ChromaDB storage: `backend/chroma_db/`

## Important Implementation Details

1. **Course Title as ID**: Course titles serve as unique identifiers across both collections. Duplicate courses (by title) are skipped during ingestion.

2. **Semantic Course Matching**: When a course name is provided in search, `_resolve_course_name()` uses vector similarity on the course catalog to find best match, enabling fuzzy queries like "MCP" to match "MCP: Build Rich-Context AI Apps with Anthropic".

3. **Context-Aware Chunking**: Chunks are prefixed with course and lesson context to improve standalone retrieval quality without requiring post-processing.

4. **Single Tool Call**: System prompt restricts Claude to maximum one search per query for efficiency. General knowledge questions should be answered without tool use.

5. **Session Persistence**: Sessions exist only in memory. Restarting the server clears all conversation history.

6. **Startup Document Loading**: Documents are loaded once at startup (`startup_event` in app.py). New documents require server restart or manual API call.
