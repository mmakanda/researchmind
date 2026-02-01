"""
Individual "nodes" (actions) that the agent can take
Think of these as the agent's skills/abilities

LangGraph concept: Agents are state machines with nodes and edges
- Nodes = actions (plan, search, synthesize)
- Edges = transitions between nodes
- State = shared data that flows through the graph
"""
from typing import TypedDict, List, Dict, Any, Annotated
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
import operator

from src.config import LLM_MODEL, LLM_TEMPERATURE, GROQ_API_KEY
from src.agent.prompts import (
    RESEARCH_AGENT_SYSTEM_PROMPT,
    PLANNING_PROMPT,
    SYNTHESIS_PROMPT,
    EVALUATION_PROMPT,
    format_search_results,
    format_sources_list
)
from src.agent.tools import ResearchTools
from src.memory.vector_store import ResearchMemory

# Define the state structure that flows through the agent
# Why TypedDict: Type safety, clear structure, easier debugging
class AgentState(TypedDict):
    """
    Shared state that all nodes can read/write
    
    The 'messages' field uses Annotated with operator.add
    This means new messages get appended (not replaced)
    """
    question: str  # Original research question
    plan: List[str]  # List of search queries to execute
    searches_done: Annotated[List[Dict], operator.add]  # Accumulate search results
    sources: Annotated[List[Dict], operator.add]  # All sources found
    findings: str  # Synthesized research report
    iteration: int  # Current iteration (prevent infinite loops)
    status: str  # PLANNING / SEARCHING / SYNTHESIZING / COMPLETE / ERROR
    messages: Annotated[List, operator.add]  # Conversation history
    memory_results: List[Dict]  # Relevant past research
    confidence: str  # HIGH / MEDIUM / LOW

# Initialize LLM (Groq with Llama 3.1 70B)
# Why Groq: 800+ tokens/sec (vs OpenAI's ~50), free tier, same API interface
llm = ChatGroq(
    api_key=GROQ_API_KEY,
    model_name=LLM_MODEL,
    temperature=LLM_TEMPERATURE
)

# Initialize tools and memory
tools = ResearchTools()
memory = ResearchMemory()

# NODE 1: Check Memory
def check_memory_node(state: AgentState) -> AgentState:
    """
    First step: Check if we've researched this before
    
    Why check memory first:
    - Save API calls and time
    - Consistent answers to similar questions
    - Build on previous knowledge
    """
    question = state["question"]
    print(f"\n🧠 Checking memory for: {question}")
    
    # Search for similar past research
    memory_results = memory.search_memory(
        query=question,
        limit=3,
        score_threshold=0.75  # High threshold = very similar
    )
    
    if memory_results:
        print(f"💡 Found {len(memory_results)} relevant past research items")
        state["memory_results"] = memory_results
        # Even if found, might want fresh info - let planner decide
    else:
        print("🆕 No similar past research found")
        state["memory_results"] = []
    
    state["status"] = "MEMORY_CHECKED"
    return state

# NODE 2: Planning
def planning_node(state: AgentState) -> AgentState:
    """
    Create a research plan: what to search for and in what order
    
    Why explicit planning:
    - More systematic than ad-hoc searching
    - Can evaluate plan quality before execution
    - Shows agent reasoning transparently
    """
    question = state["question"]
    memory_context = state.get("memory_results", [])
    
    print(f"\n📋 Creating research plan...")
    
    # Build planning prompt with memory context
    memory_summary = ""
    if memory_context:
        memory_summary = "RELEVANT PAST RESEARCH:\n" + "\n".join([
            f"- {m['question']}: {m['findings'][:100]}..."
            for m in memory_context[:2]
        ])
    
    planning_prompt = PLANNING_PROMPT.format(question=question)
    if memory_summary:
        planning_prompt += f"\n\n{memory_summary}\n\nConsider this past research but prioritize fresh information."
    
    # Get plan from LLM
    messages = [
        SystemMessage(content=RESEARCH_AGENT_SYSTEM_PROMPT),
        HumanMessage(content=planning_prompt)
    ]
    
    response = llm.invoke(messages)
    plan_text = response.content
    
    # Extract search queries (simple parsing, could be more robust)
    # Look for queries in list format
    queries = []
    for line in plan_text.split('\n'):
        if '"' in line or "'" in line:
            # Extract quoted strings
            import re
            found = re.findall(r'["\']([^"\']+)["\']', line)
            queries.extend(found)
    
    # Fallback: if parsing failed, create basic queries
    if not queries:
        queries = [
            question,
            f"{question} latest research",
            f"{question} expert opinions"
        ]
    
    print(f"📝 Plan: {len(queries)} searches")
    for i, q in enumerate(queries, 1):
        print(f"  {i}. {q}")
    
    state["plan"] = queries[:5]  # Limit to 5 searches
    state["status"] = "PLANNED"
    state["messages"].append(HumanMessage(content=f"Research plan: {queries}"))
    
    return state

# NODE 3: Execute Search
def search_node(state: AgentState) -> AgentState:
    """
    Execute the search plan
    
    Performs all planned searches and collects results
    """
    plan = state["plan"]
    current_iteration = state.get("iteration", 0)
    
    print(f"\n🔍 Executing searches (iteration {current_iteration})...")
    
    all_sources = []
    for i, query in enumerate(plan, 1):
        print(f"\n  Search {i}/{len(plan)}: {query}")
        
        results = tools.web_search(query, num_results=3)
        
        if results:
            all_sources.extend(results)
            print(f"    ✅ Found {len(results)} results")
        else:
            print(f"    ⚠️ No results")
    
    # Deduplicate by URL
    seen_urls = set()
    unique_sources = []
    for source in all_sources:
        if source['url'] not in seen_urls:
            seen_urls.add(source['url'])
            unique_sources.append(source)
    
    print(f"\n📊 Total unique sources: {len(unique_sources)}")
    
    state["sources"].extend(unique_sources)
    state["searches_done"].append({
        "iteration": current_iteration,
        "queries": plan,
        "results_count": len(unique_sources)
    })
    state["status"] = "SEARCHED"
    state["iteration"] = current_iteration + 1
    
    return state

# NODE 4: Evaluate Progress
def evaluate_node(state: AgentState) -> AgentState:
    """
    Assess if we have enough information to answer
    
    Why evaluate explicitly:
    - Prevents premature synthesis with insufficient data
    - Identifies gaps that need more searching
    - Shows critical thinking
    """
    question = state["question"]
    sources = state.get("sources", [])
    iteration = state.get("iteration", 0)
    
    print(f"\n🤔 Evaluating research progress...")
    
    # Simple heuristics for whether to continue
    has_enough = len(sources) >= 5  # At least 5 sources
    max_iterations_reached = iteration >= 3  # Max 3 search rounds
    
    # Analyze source quality
    analysis = tools.analyze_sources(sources)
    quality_good = analysis["quality_score"] > 0.6
    
    print(f"  Sources: {len(sources)}")
    print(f"  Quality score: {analysis['quality_score']}")
    print(f"  Iteration: {iteration}/3")
    
    # Decide: continue or synthesize
    if (has_enough and quality_good) or max_iterations_reached:
        state["status"] = "READY_TO_SYNTHESIZE"
        state["confidence"] = "HIGH" if quality_good else "MEDIUM"
        print("  ✅ Ready to synthesize findings")
    else:
        state["status"] = "NEEDS_MORE_SEARCH"
        state["confidence"] = "LOW"
        print("  🔄 Need more research")
        
        # Generate refined search query for next iteration
        state["plan"] = [
            f"{question} comprehensive analysis",
            f"{question} recent developments"
        ]
    
    return state

# NODE 5: Synthesize Report
def synthesis_node(state: AgentState) -> AgentState:
    """
    Combine all findings into final research report
    
    The most important node - turns raw sources into insights
    """
    question = state["question"]
    sources = state.get("sources", [])
    confidence = state.get("confidence", "MEDIUM")
    
    print(f"\n✍️ Synthesizing research report...")
    
    # Prepare sources summary for LLM
    sources_text = format_search_results(sources[:15])  # Limit for token count
    sources_list = format_sources_list(sources)
    
    # Build synthesis prompt
    synthesis_prompt = SYNTHESIS_PROMPT.format(
        question=question,
        sources_summary=sources_text
    )
    
    # Add confidence disclaimer if low
    if confidence == "LOW":
        synthesis_prompt += "\n\nNOTE: Limited sources found. Clearly indicate uncertainties."
    
    # Generate final report
    messages = [
        SystemMessage(content=RESEARCH_AGENT_SYSTEM_PROMPT),
        HumanMessage(content=synthesis_prompt)
    ]
    
    response = llm.invoke(messages)
    findings = response.content
    
    # Store in memory for future use
    memory.store_research(
        question=question,
        findings=findings,
        sources=sources,
        metadata={"confidence": confidence}
    )
    
    print(f"✅ Research complete! ({len(findings)} characters)")
    
    state["findings"] = findings
    state["status"] = "COMPLETE"
    
    return state

# NODE 6: Error Handler
def error_node(state: AgentState) -> AgentState:
    """
    Handle errors gracefully
    
    Instead of crashing, try to give partial answer
    """
    question = state["question"]
    sources = state.get("sources", [])
    
    print("\n⚠️ Error occurred, attempting recovery...")
    
    if sources:
        # We have some sources, try partial synthesis
        partial_findings = f"Based on limited available sources:\n\n"
        for i, source in enumerate(sources[:3], 1):
            partial_findings += f"{i}. {source['title']}\n{source['content'][:200]}...\n\n"
        
        state["findings"] = partial_findings + "\n\nNote: Research incomplete due to errors."
    else:
        state["findings"] = f"Unable to complete research on: {question}\nNo sources could be retrieved."
    
    state["status"] = "ERROR_RECOVERED"
    state["confidence"] = "LOW"
    
    return state

# Why this node-based architecture:
# 1. Modularity: Each node does one thing, easy to test/modify
# 2. Transparency: Can see what agent is doing at each step
# 3. Control: Explicit state transitions, no black box
# 4. Debuggability: Print statements show agent reasoning
# 5. Extensibility: Easy to add new nodes (fact-checking, etc.)

# Interview talking points:
# "I used a state machine architecture because agent reasoning needs to be
# transparent and controllable. Each node is a discrete action with clear
# inputs/outputs, making the system debuggable and testable. Alternative
# approaches like ReAct loops work but are harder to reason about."