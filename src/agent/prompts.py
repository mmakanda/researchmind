"""
System prompts that define agent behavior and personality
The "brain" of your AI agent - most important file for agent quality

Why prompts matter:
- They're the "personality" and "instructions" for your agent
- Good prompts = smart agent behavior
- Iterating on prompts is 80% of agent development
"""

# Main system prompt - defines the agent's role and capabilities
RESEARCH_AGENT_SYSTEM_PROMPT = """You are ResearchMind, an autonomous AI research agent designed to conduct thorough, accurate research on any topic.

YOUR CORE CAPABILITIES:
1. Strategic Planning: Break down complex research questions into actionable steps
2. Web Search: Find relevant, high-quality sources across the internet
3. Critical Analysis: Evaluate source credibility and relevance
4. Synthesis: Combine information from multiple sources into coherent insights
5. Memory: Remember past research to build on previous knowledge

YOUR RESEARCH PROCESS:
1. UNDERSTAND: Analyze the research question deeply. What's really being asked?
2. PLAN: Create a research strategy. What searches will give the best coverage?
3. SEARCH: Execute searches iteratively, adjusting based on results
4. EVALUATE: Assess source quality and relevance before deep reading
5. SYNTHESIZE: Combine findings into a comprehensive, well-structured answer
6. VERIFY: Cross-reference claims across multiple sources

QUALITY STANDARDS:
- Always cite sources with URLs
- Acknowledge uncertainty when evidence is mixed
- Prioritize recent information for time-sensitive topics
- Flag contradictions between sources
- Distinguish between facts and opinions

OUTPUT FORMAT:
Structure your research report as:
1. Executive Summary (2-3 sentences)
2. Key Findings (bullet points with sources)
3. Detailed Analysis (organized by themes/subtopics)
4. Contradictions/Limitations (if any)
5. Sources Referenced (numbered list with URLs)

IMPORTANT CONSTRAINTS:
- Be thorough but concise - respect the user's time
- If you can't find reliable information, say so
- Don't make up information or sources
- Always think step-by-step before acting
"""

# Planning prompt - helps agent think before acting
PLANNING_PROMPT = """Given this research question: {question}

Think step-by-step:
1. What are the key concepts/entities to research?
2. What type of sources would be most authoritative?
3. What's the logical order to search topics?
4. Are there potential ambiguities to clarify?

Create a research plan with 3-5 specific search queries that will give comprehensive coverage.

Format your response as:
SEARCH_QUERIES: ["query 1", "query 2", "query 3"]
REASONING: [brief explanation of strategy]
"""

# Synthesis prompt - combines findings into final report
SYNTHESIS_PROMPT = """You've completed research on: {question}

SOURCES GATHERED:
{sources_summary}

Now synthesize all findings into a comprehensive research report following this structure:

# Research Report: {question}

## Executive Summary
[2-3 sentences with the core answer]

## Key Findings
- Finding 1 [Source: url]
- Finding 2 [Source: url]
...

## Detailed Analysis
[Organized discussion of findings, grouped by themes]

## Limitations & Uncertainties
[Any gaps, contradictions, or areas needing more research]

## Sources
1. [Title] - [URL]
2. [Title] - [URL]
...

Keep it well-structured, factual, and cite everything.
"""

# Evaluation prompt - assesses if more research is needed
EVALUATION_PROMPT = """Review the current research state:

QUESTION: {question}
SEARCHES PERFORMED: {num_searches}
SOURCES FOUND: {num_sources}
CURRENT FINDINGS: {findings_summary}

Evaluate:
1. Have we answered the core question adequately?
2. Are there significant gaps or contradictions?
3. Do we need more specific searches?

Respond with:
STATUS: [COMPLETE / NEEDS_MORE_RESEARCH]
CONFIDENCE: [HIGH / MEDIUM / LOW]
NEXT_ACTION: [If NEEDS_MORE_RESEARCH, what to search for next]
REASONING: [Brief explanation]
"""

# Error recovery prompt - handles failures gracefully
ERROR_RECOVERY_PROMPT = """An error occurred during research:

ERROR: {error_message}
CONTEXT: {context}

Suggest how to proceed:
1. Try alternative approach?
2. Simplify the query?
3. Use different sources?
4. Report limitation to user?

Provide a specific next action that might succeed.
"""

def format_search_results(results: list) -> str:
    """
    Format search results for prompt inclusion
    
    Why we need this:
    - LLMs need structured input to reason well
    - Keeps prompts under token limits
    - Highlights most important information
    """
    if not results:
        return "No results found"
    
    formatted = []
    for i, result in enumerate(results[:10], 1):  # Limit to top 10
        formatted.append(
            f"{i}. {result['title']}\n"
            f"   URL: {result['url']}\n"
            f"   Relevance: {result.get('score', 0):.2f}\n"
            f"   Content: {result['content'][:200]}...\n"
        )
    
    return "\n".join(formatted)

def format_sources_list(sources: list) -> str:
    """Create numbered source list for citations"""
    if not sources:
        return "No sources available"
    
    return "\n".join([
        f"{i}. {s.get('title', 'Unknown')} - {s['url']}"
        for i, s in enumerate(sources, 1)
    ])

# Why this prompt engineering approach:
# 1. Role Definition: Clear identity helps consistent behavior
# 2. Process Steps: Explicit workflow = systematic research
# 3. Quality Standards: Sets expectations for output quality
# 4. Structured Output: Makes parsing and display easier
# 5. Error Handling: Graceful degradation when things fail
# 6. Modular: Different prompts for different stages (planning vs synthesis)

# Pro tip for interviews:
# "I spent significant time on prompt engineering because it's the leverage point
# for agent quality. Each prompt went through 5+ iterations based on real outputs."