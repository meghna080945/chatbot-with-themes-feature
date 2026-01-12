# Sequential Tool Calling Implementation

## Overview

Successfully refactored `ai_generator.py` to support **sequential tool calling**, allowing Claude to make up to 2 tool calls in separate API rounds. This enables complex queries that require multiple searches for comparisons, multi-part questions, or gathering information from different sources.

## What Changed

### 1. Configuration (`backend/config.py`)

Added new configuration parameter:
```python
MAX_TOOL_ROUNDS: int = 2  # Maximum sequential tool calling rounds
```

### 2. System Prompt (`backend/ai_generator.py`)

Updated `SYSTEM_PROMPT` to guide Claude on when to use sequential tool calls:

**Key additions:**
- "You can make up to 2 tool calls total across the conversation"
- Guidance on when to use multiple calls (comparisons, multi-part questions)
- Guidance on when to use single call (simple lookups, sufficient first results)
- Instructions to synthesize all tool results without meta-commentary

### 3. Core Logic Refactoring (`backend/ai_generator.py`)

**Old Behavior:**
```python
# Single-round approach
1. API call with tools
2. If tool_use: execute tools
3. Final API call WITHOUT tools (forced synthesis)
```

**New Behavior:**
```python
# Multi-round approach (up to 2 rounds)
while rounds_completed < max_rounds:
    1. API call with tools
    2. If no tool_use: return response (done)
    3. If tool_use: execute tools, append to messages
    4. Continue to next round

# After max rounds: final synthesis call
```

**Key Implementation Details:**

**Method: `generate_response()`**
- Added `max_rounds` parameter (default: 2)
- Replaced single tool execution with iterative loop
- Tools remain available across ALL rounds (not removed mid-flow)
- Messages list accumulates: `[user_query, asst_tool1, tool_results1, asst_tool2, tool_results2, ...]`

**New Helper Methods:**
- `_execute_and_append_tools()`: Executes tools and appends results to messages list (mutates in place)
- `_extract_text_from_response()`: Extracts text content from API response

**Removed:**
- Old `_handle_tool_execution()` method (replaced by loop logic)

### 4. Termination Conditions

The system stops when:
1. **Claude is done** (`stop_reason != "tool_use"`) - most common
2. **Max rounds reached** (`rounds_completed >= max_rounds`) - then makes final synthesis call
3. **No tool manager** - returns immediately
4. **API error** - caught and returned as error message

### 5. Test Coverage (`backend/tests/test_ai_generator.py`)

Added comprehensive new test suite: `TestSequentialToolCalling`

**New Tests:**
1. `test_two_sequential_tool_calls()` - Comparison query using 2 rounds
2. `test_max_rounds_exhausted_forces_synthesis()` - Ensures final call without tools
3. `test_message_accumulation_across_rounds()` - Verifies message structure
4. `test_single_round_still_works()` - Backward compatibility
5. `test_tool_error_in_first_round()` - Error handling

**Test Results:**
- ✅ All 13 AI generator tests pass
- ✅ All existing tests remain functional (backward compatible)
- ✅ External behavior verified (API call counts, tool executions, results)

## Use Cases Now Supported

### Example 1: Comparison Query
```
User: "Compare MCP lesson 3 with Advanced Retrieval lesson 5"

Round 1: Claude calls search_course_content for MCP lesson 3
         → Gets content

Round 2: Claude calls search_course_content for Advanced Retrieval lesson 5
         → Gets content

Final: Claude synthesizes comparison of both lessons
```

### Example 2: Multi-Part Question
```
User: "Search for a course that discusses the same topic as lesson 4 of course X"

Round 1: Claude calls get_course_outline for course X
         → Gets lesson 4 title

Round 2: Claude calls search_course_content using lesson 4 title
         → Finds matching courses

Final: Claude provides complete answer with matching courses
```

### Example 3: Building Comprehensive Answer
```
User: "What is MCP and give me examples from different courses"

Round 1: Claude calls search_course_content for "MCP introduction"
         → Gets definition

Round 2: Claude calls search_course_content for "MCP examples"
         → Gets examples from multiple courses

Final: Claude synthesizes complete answer with definition + examples
```

## Performance Impact

| Metric | Before | After (Worst Case) | Change |
|--------|--------|-------------------|--------|
| API Calls | 1-2 | 1-3 | +50% |
| Latency | 2-4s | 2-6s | +50% |
| Token Usage | ~700 | ~2100 | +200% worst case |
| Comparison Queries | ❌ Limited | ✅ Supported | Quality++ |

**Trade-off:** Acceptable for educational content where answer quality > speed.

## Message Flow Example

**Two-round comparison query:**

```python
# Initial state
messages = [{"role": "user", "content": "Compare A with B"}]

# After Round 1
messages = [
    {"role": "user", "content": "Compare A with B"},
    {"role": "assistant", "content": [tool_use_block_A]},
    {"role": "user", "content": [tool_result_A]}
]

# After Round 2
messages = [
    {"role": "user", "content": "Compare A with B"},
    {"role": "assistant", "content": [tool_use_block_A]},
    {"role": "user", "content": [tool_result_A]},
    {"role": "assistant", "content": [tool_use_block_B]},
    {"role": "user", "content": [tool_result_B]}
]

# Final API call gets full context to synthesize
```

## Error Handling

**Tool Execution Errors:**
- Caught and wrapped as error strings
- Passed to Claude as tool results
- Claude can acknowledge limitation or retry with different parameters

**API Errors:**
- Caught at API call level
- Returned as error message to user
- No exceptions raised

**Max Rounds Exceeded:**
- Final synthesis call made without tools
- Forces Claude to provide answer with available information

## Backward Compatibility

✅ **Fully backward compatible**

- Single-round queries work exactly as before
- If Claude returns answer after first tool call, only 2 API calls made (not 3)
- Existing code calling `generate_response()` without `max_rounds` parameter uses default of 2
- All existing tests pass without modification

## Architecture Decisions

### Why Iterative Loop Over Alternatives?

**Considered:**
1. Recursive approach - Less familiar, harder to debug
2. State machine - Over-engineered for 2 rounds
3. Pipeline/middleware - Too much abstraction
4. Event-driven - Massive overkill

**Chose: Simple iterative loop** ✅
- Most readable and maintainable
- Clear control flow with explicit rounds
- Easy to test (mock API, verify call counts)
- Standard Python pattern
- Minimal code change from existing implementation

### Why Keep Tools Available Across Rounds?

**Previous bug:** Tools were removed after first execution (line 131 in old code)
**Fix:** Keep tools in API params for all calls until max rounds reached
**Benefit:** Claude can decide whether to use tools again based on first results

## Monitoring Recommendations

Track these metrics to understand usage:
1. **Round distribution**: % queries using 0, 1, or 2 rounds
2. **Tool usage**: Which tool combinations are most common
3. **Latency**: P50, P95, P99 response times
4. **Token costs**: Average tokens per query type
5. **Answer quality**: User satisfaction by query type

## Future Enhancements

Possible improvements (not implemented):
1. **Dynamic max rounds**: Allow per-query override of `max_rounds`
2. **Streaming**: Stream intermediate results for better UX
3. **Caching**: Cache tool results across similar queries in session
4. **Parallel tools**: Execute multiple tools simultaneously within a round
5. **Tool budgets**: More sophisticated token/cost management

## Files Modified

1. **backend/config.py** - Added `MAX_TOOL_ROUNDS = 2`
2. **backend/ai_generator.py** - Refactored `generate_response()`, updated prompt, added helper methods
3. **backend/tests/test_ai_generator.py** - Added 5 new sequential tests

## Verification

```bash
# Run AI generator tests
cd backend
uv run pytest tests/test_ai_generator.py -v

# Results
13 passed in 0.24s ✅

# All tests include:
- 8 original tests (all pass)
- 5 new sequential tests (all pass)
```

## Example Test Demonstrating Sequential Behavior

```python
def test_two_sequential_tool_calls(self, mock_anthropic_client, ai_generator):
    """Test comparison query using two sequential tool calls"""
    # Mock 3 API calls: Round 1, Round 2, Final synthesis
    mock_anthropic_client.messages.create.side_effect = [
        round1_response,  # tool_use: search MCP lesson 3
        round2_response,  # tool_use: search Advanced Retrieval lesson 5
        final_response    # end_turn: comparison answer
    ]

    result = ai_generator.generate_response(
        query="Compare MCP lesson 3 with Advanced Retrieval lesson 5",
        tools=tools,
        tool_manager=mock_tool_manager
    )

    # Verify
    assert mock_anthropic_client.messages.create.call_count == 3
    assert mock_tool_manager.execute_tool.call_count == 2
    assert "comparison" in result.lower()
```

## Summary

✅ **Implementation Complete and Tested**

The refactoring successfully enables Claude to make intelligent decisions about when to gather additional information through sequential tool calls, significantly improving answer quality for complex queries while maintaining full backward compatibility with existing single-round behavior.
