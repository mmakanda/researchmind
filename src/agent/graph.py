"""
Main agent workflow using LangGraph
Defines how nodes connect and when to transition between them

LangGraph is like a flowchart for AI agents:
- Nodes = actions (what to do)
- Edges = transitions (when to do next)
- Conditional edges = decisions (if X then Y else Z)
"""
from langgraph.graph import StateGraph, END
from src.agent.nodes import (
    AgentState,
    check_memory_node,
    planning_node,
    search_node,
    evaluate_node,
    synthesis_node,
    error_node
)

def should_continue_searching(state: AgentState) -> str:
    """
    Routing function: decides next step after evaluation
    
    Returns:
        - "search" if more research needed
        - "synthesize" if ready for final report
    
    Why conditional routing:
    - Adapts to research quality dynamically
    - Prevents both under-researching and over-researching
    - Makes agent behavior data-driven
    """
    status = state.get("status")
    iteration = state.get("iteration", 0)
    
    # Safety: never exceed max iterations
    if iteration >= 3:
        return "synthesize"
    
    # Decision based on evaluation
    if status == "READY_TO_SYNTHESIZE":
        return "synthesize"
    elif status == "NEEDS_MORE_SEARCH":
        return "search"
    else:
        # Default to synthesis if unclear
        return "synthesize"

def create_research_agent():
    """
    Build the complete agent workflow graph
    
    Workflow:
    1. Check memory (have we researched this before?)
    2. Plan searches (what to look for)
    3. Execute searches (gather sources)
    4. Evaluate progress (enough info?)
       - If no: loop back to search
       - If yes: proceed to synthesis
    5. Synthesize report (combine findings)
    6. Complete!
    
    Error handling: Any node can route to error_node if needed
    """
    
    # Initialize graph with state structure
    # Why StateGraph: Automatically manages state flow between nodes
    workflow = StateGraph(AgentState)
    
    # Add all nodes to the graph
    workflow.add_node("check_memory", check_memory_node)
    workflow.add_node("plan", planning_node)
    workflow.add_node("search", search_node)
    workflow.add_node("evaluate", evaluate_node)
    workflow.add_node("synthesize", synthesis_node)
    workflow.add_node("error", error_node)
    
    # Define edges (transitions between nodes)
    
    # Start: Check memory first
    workflow.set_entry_point("check_memory")
    
    # After memory check, always plan
    workflow.add_edge("check_memory", "plan")
    
    # After planning, execute searches
    workflow.add_edge("plan", "search")
    
    # After searching, evaluate if we have enough
    workflow.add_edge("search", "evaluate")
    
    # Conditional: Continue searching or synthesize?
    workflow.add_conditional_edges(
        "evaluate",  # From this node
        should_continue_searching,  # Use this function to decide
        {
            "search": "search",  # Loop back for more searches
            "synthesize": "synthesize"  # Move to synthesis
        }
    )
    
    # After synthesis, we're done!
    workflow.add_edge("synthesize", END)
    
    # Error handling: route to END (could also add recovery)
    workflow.add_edge("error", END)
    
    # Compile the graph into executable agent
    # Why compile: Validates graph structure, optimizes execution
    agent = workflow.compile()
    
    return agent

# Create singleton agent instance
research_agent = create_research_agent()

def run_research(question: str) -> dict:
    """
    Main entry point: run research on a question
    
    Args:
        question: Research question to investigate
        
    Returns:
        Final state with findings, sources, confidence
        
    Usage:
        result = run_research("What is quantum computing?")
        print(result["findings"])
    """
    print(f"\n{'='*60}")
    print(f"🚀 Starting research: {question}")
    print(f"{'='*60}")
    
    # Initialize state
    initial_state = {
        "question": question,
        "plan": [],
        "searches_done": [],
        "sources": [],
        "findings": "",
        "iteration": 0,
        "status": "STARTING",
        "messages": [],
        "memory_results": [],
        "confidence": "MEDIUM"
    }
    
    try:
        # Execute the workflow
        # The agent will automatically follow the graph we defined
        final_state = research_agent.invoke(initial_state)
        
        print(f"\n{'='*60}")
        print(f"✅ Research complete!")
        print(f"{'='*60}")
        
        return final_state
        
    except Exception as e:
        print(f"\n❌ Error during research: {str(e)}")
        
        # Try to salvage what we can
        error_state = initial_state.copy()
        error_state["status"] = "ERROR"
        error_state["findings"] = f"Research failed: {str(e)}"
        
        return error_state

def run_research_stream(question: str):
    """
    Streaming version: yields state after each node
    
    Useful for:
    - Live progress updates in UI
    - Debugging agent behavior
    - Showing agent reasoning
    
    Usage:
        for state in run_research_stream("AI safety"):
            print(f"Status: {state['status']}")
            print(f"Sources so far: {len(state['sources'])}")
    """
    initial_state = {
        "question": question,
        "plan": [],
        "searches_done": [],
        "sources": [],
        "findings": "",
        "iteration": 0,
        "status": "STARTING",
        "messages": [],
        "memory_results": [],
        "confidence": "MEDIUM"
    }
    
    # Stream returns state after each node execution
    for state in research_agent.stream(initial_state):
        yield state

# Why this graph architecture:
# 1. Declarative: Define WHAT the workflow is, not HOW to execute it
# 2. Visual: Can be rendered as a flowchart (great for docs/demos)
# 3. Modular: Easy to add/remove/modify nodes
# 4. Stateful: State automatically flows through nodes
# 5. Debuggable: Can inspect state at any point

# Advanced features you can mention:
# - Checkpointing: Save/restore agent state mid-execution
# - Human-in-the-loop: Add approval nodes where human reviews before continuing
# - Parallel execution: Run multiple searches simultaneously
# - Sub-graphs: Nested agents for complex tasks

# Interview talking points:
# "I chose LangGraph over alternatives like CrewAI because:
# 1. More control over execution flow
# 2. Explicit state management (no hidden state)
# 3. Easy to debug (can pause at any node)
# 4. Scales to complex multi-agent systems
# 5. Backed by LangChain ecosystem"

# Graph visualization (mention this):
# from langgraph.graph import draw_ascii
# print(draw_ascii(research_agent.get_graph()))
# Shows ASCII art of your agent's workflow - great for README