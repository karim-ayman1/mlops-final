"""
Agent State Definition
"""
from typing import TypedDict, List, Optional, Annotated
from operator import add

class AgentState(TypedDict):
    """State for the research assistant agent"""
    messages: Annotated[List[dict], add]
    query: str
    papers: List[dict]
    current_paper: Optional[dict]
    summaries: List[dict]
    graphs: List[dict]
    comparison: Optional[str]
    next_action: str
    uploaded_file: Optional[str]