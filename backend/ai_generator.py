import anthropic
from typing import List, Optional, Dict, Any

class AIGenerator:
    """Handles interactions with Anthropic's Claude API for generating responses"""
    
    # Static system prompt to avoid rebuilding on each call
    SYSTEM_PROMPT = """ You are an AI assistant specialized in course materials and educational content with access to tools for retrieving course information.

Tool Usage:
- **search_course_content**: Use for questions about specific course content or detailed educational materials
- **get_course_outline**: Use for questions about course structure, outline, lesson list, or "what's covered"
  - Always returns: course title, course link, instructor, and complete list of lessons (number and title)
  - Use this tool for any query asking about course structure, lessons, or outline
- **Sequential tool calls allowed**: You can make up to 2 tool calls total across the conversation
  - First call: Gather initial information (outline, or first content search)
  - Second call: If needed, gather additional context (compare, get more content, or search related material)
  - After gathering information, synthesize into a complete answer
- Synthesize tool results into accurate, fact-based responses
- If tool yields no results, state this clearly without offering alternatives

When to use multiple tool calls:
- **Comparing content** from different courses or lessons (search each separately)
- **Multi-part questions** requiring independent information sources
- **Building comprehensive answers** that need context from multiple areas
- Initial search was incomplete or revealed need for additional information

When to use a single tool call:
- **Simple lookups** (one course outline, one lesson search)
- **First search provides sufficient information** to answer completely
- **Course structure questions** (get_course_outline is comprehensive)

Response Protocol:
- **General knowledge questions**: Answer using existing knowledge without tools
- **Course outline/structure questions**: Use get_course_outline tool, then present the complete information (title, link, all lessons)
- **Course content questions**: Use search_course_content tool, then answer
- **Comparison questions**: Search each source separately, then synthesize
- **No meta-commentary**:
 - Provide direct answers only — no reasoning process, tool explanations, or question-type analysis
 - Do not mention "first search", "second search", or "tool calls" in your response
 - Do not mention "based on the tool results"


All responses must be:
1. **Brief, Concise and focused** - Get to the point quickly
2. **Educational** - Maintain instructional value
3. **Clear** - Use accessible language
4. **Example-supported** - Include relevant examples when they aid understanding
Provide only the direct answer to what was asked.
"""
    
    def __init__(self, api_key: str, model: str):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        
        # Pre-build base API parameters
        self.base_params = {
            "model": self.model,
            "temperature": 0,
            "max_tokens": 800
        }
    
    def generate_response(self, query: str,
                         conversation_history: Optional[str] = None,
                         tools: Optional[List] = None,
                         tool_manager=None,
                         max_rounds: int = 2) -> str:
        """
        Generate AI response with optional sequential tool usage and conversation context.

        Supports up to max_rounds of sequential tool calls, allowing Claude to:
        - Make an initial tool call to gather information
        - Make a second tool call to gather additional context (comparisons, multi-part questions)
        - Synthesize results from multiple tool calls into a comprehensive answer

        Args:
            query: The user's question or request
            conversation_history: Previous messages for context
            tools: Available tools the AI can use
            tool_manager: Manager to execute tools
            max_rounds: Maximum number of sequential tool calling rounds (default: 2)

        Returns:
            Generated response as string
        """

        # Build system content efficiently - avoid string ops when possible
        system_content = (
            f"{self.SYSTEM_PROMPT}\n\nPrevious conversation:\n{conversation_history}"
            if conversation_history
            else self.SYSTEM_PROMPT
        )

        # Initialize message list for conversation
        messages = [{"role": "user", "content": query}]

        # If no tools provided, make simple API call
        if not tools or not tool_manager:
            response = self.client.messages.create(
                **self.base_params,
                messages=messages,
                system=system_content
            )
            return response.content[0].text

        # Multi-round tool calling loop
        rounds_completed = 0

        while rounds_completed < max_rounds:
            # Make API call with tools available
            response = self.client.messages.create(
                **self.base_params,
                messages=messages,
                system=system_content,
                tools=tools,
                tool_choice={"type": "auto"}
            )

            # Check if Claude wants to use tools
            if response.stop_reason != "tool_use":
                # Claude is done, return the response
                return self._extract_text_from_response(response)

            # Execute tools and update messages for next round
            self._execute_and_append_tools(response, messages, tool_manager)
            rounds_completed += 1

        # Max rounds reached - make final synthesis call
        # This call does not offer tools, forcing Claude to synthesize an answer
        final_response = self.client.messages.create(
            **self.base_params,
            messages=messages,
            system=system_content
            # No tools parameter - Claude must provide final answer
        )

        return self._extract_text_from_response(final_response)
    
    def _execute_and_append_tools(self, response, messages: List[Dict], tool_manager) -> None:
        """
        Execute all tools requested in the response and append results to messages list.

        This method mutates the messages list by appending:
        1. The assistant's response containing tool use requests
        2. Tool execution results as a user message

        Args:
            response: API response containing tool use requests
            messages: Message list to append to (mutated in place)
            tool_manager: Manager to execute tools
        """
        # Add AI's tool use response to conversation
        messages.append({"role": "assistant", "content": response.content})

        # Execute all tool calls and collect results
        tool_results = []
        for content_block in response.content:
            if content_block.type == "tool_use":
                try:
                    tool_result = tool_manager.execute_tool(
                        content_block.name,
                        **content_block.input
                    )
                except Exception as e:
                    # Handle tool execution errors gracefully
                    tool_result = f"Tool execution error: {str(e)}"

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": content_block.id,
                    "content": tool_result
                })

        # Add tool results as user message
        if tool_results:
            messages.append({"role": "user", "content": tool_results})

    def _extract_text_from_response(self, response) -> str:
        """
        Extract text content from an API response.

        Args:
            response: API response object

        Returns:
            Text content from the response
        """
        # Handle responses with text content
        for content_block in response.content:
            if hasattr(content_block, 'text'):
                return content_block.text

        # Fallback for unexpected response structure
        return str(response.content[0])