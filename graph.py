"""
LangGraph Agent for Research Assistant
Orchestrates the workflow using LangGraph
"""
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langchain_core.messages import HumanMessage, SystemMessage
from state import AgentState
from tools import tools_list
from llm import llm

# Bind tools to LLM
llm_with_tools = llm.bind_tools(tools_list)

# Create tool node
tool_node = ToolNode(tools_list)


def route_action(state: AgentState) -> str:
    """
    Determine the next action based on state
    Routes to either tools execution or end
    """
    messages = state.get("messages", [])
    
    if not messages:
        return "agent"
    
    last_message = messages[-1]
    
    # If last message has tool calls, execute tools
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    
    return END


def agent_node(state: AgentState) -> AgentState:
    """
    Main agent reasoning node
    Processes user queries and decides which tools to use
    """
    messages = state.get("messages", [])
    query = state.get("query", "")
    papers = state.get("papers", [])
    uploaded_file = state.get("uploaded_file")
    
    # System prompt for the research assistant
    system_prompt = """You are a research assistant helping students with academic papers.

Your capabilities:
1. Search for papers on ArXiv using search_arxiv
2. Download and analyze papers using download_and_extract_paper
3. Extract content from uploaded PDFs using extract_uploaded_paper
4. Analyze paper structure using analyze_paper_structure
5. Generate statistics using generate_paper_statistics
6. Create comparison graphs using create_comparison_graph

When analyzing papers:
- Provide a clear, structured summary with: main topic, methodology, key findings, and contributions
- Be concise but informative (2-3 paragraphs)

When comparing papers:
- Highlight similarities and differences in methods and results
- Note unique contributions of each paper

Always respond directly with analysis, not just tool usage confirmations."""

    # Build message history
    if not messages:
        messages = [SystemMessage(content=system_prompt)]
    
    # Add user query if not already in messages
    if query and not any(isinstance(m, HumanMessage) and query in m.content for m in messages):
        messages.append(HumanMessage(content=query))
    
    # Add context about papers if available
    if papers and len(papers) > 0:
        context = f"\n\nContext: Currently working with {len(papers)} papers."
        if messages and isinstance(messages[-1], HumanMessage):
            messages[-1].content += context
    
    # Add uploaded file context
    if uploaded_file:
        context = f"\n\nContext: User uploaded file at: {uploaded_file}"
        if messages and isinstance(messages[-1], HumanMessage):
            messages[-1].content += context
    
    # Get response from LLM with tools
    response = llm_with_tools.invoke(messages)
    messages.append(response)
    
    return {
        **state,
        "messages": messages
    }


def create_research_agent():
    """
    Create and compile the research assistant agent graph
    
    Returns:
        Compiled LangGraph workflow
    """
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_node)
    
    # Set entry point
    workflow.set_entry_point("agent")
    
    # Add conditional edges
    workflow.add_conditional_edges(
        "agent",
        route_action,
        {
            "tools": "tools",
            "agent": "agent",
            END: END
        }
    )
    
    # Tools always go back to agent
    workflow.add_edge("tools", "agent")
    
    return workflow.compile()


# Create the agent instance
research_agent = create_research_agent()


def run_agent(query: str, uploaded_file: str = None):
    """
    Run the research agent with a query
    
    Args:
        query: User's research query
        uploaded_file: Path to uploaded file (optional)
        
    Returns:
        Final state with results
    """
    initial_state = {
        "messages": [],
        "query": query,
        "papers": [],
        "current_paper": None,
        "summaries": [],
        "graphs": [],
        "comparison": None,
        "next_action": query,
        "uploaded_file": uploaded_file
    }
    
    # Run the agent
    final_state = research_agent.invoke(initial_state)
    return final_state