"""
Streamlit UI for ResearchMind AI Agent
Portfolio-ready demo application

NOTE:
- API keys are NOT hardcoded
- Keys are loaded from environment variables via src.config
"""

import streamlit as st
from datetime import datetime
import json

from src.agent.graph import run_research, run_research_stream
from src.memory.vector_store import ResearchMemory
from src.config import validate_config

# -------------------------------------------------------------------
# Page configuration
# -------------------------------------------------------------------
st.set_page_config(
    page_title="ResearchMind AI Agent",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -------------------------------------------------------------------
# Custom styling
# -------------------------------------------------------------------
st.markdown(
    """
    <style>
        .main-header {
            font-size: 3rem;
            font-weight: bold;
            background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.5rem;
        }
        .subtitle {
            font-size: 1.2rem;
            color: #666;
            margin-bottom: 2rem;
        }
        .confidence-high { color: #00cc00; font-weight: bold; }
        .confidence-medium { color: #ff9900; font-weight: bold; }
        .confidence-low { color: #ff3300; font-weight: bold; }
    </style>
    """,
    unsafe_allow_html=True,
)

# -------------------------------------------------------------------
# Session state
# -------------------------------------------------------------------

def initialize_session_state():
    if "research_history" not in st.session_state:
        st.session_state.research_history = []
    if "current_research" not in st.session_state:
        st.session_state.current_research = None
    if "memory" not in st.session_state:
        st.session_state.memory = ResearchMemory()

# -------------------------------------------------------------------
# UI rendering helpers
# -------------------------------------------------------------------

def render_header():
    st.markdown('<p class="main-header">🧠 ResearchMind AI</p>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Autonomous Research Agent with Memory</p>', unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Model", "Llama 3.x (Groq)")
    with col2:
        st.metric("Framework", "LangGraph")
    with col3:
        stats = st.session_state.memory.get_stats()
        st.metric("Memory Items", stats.get("total_research_items", 0))


def render_sidebar():
    with st.sidebar:
        st.header("⚙️ Settings")

        st.subheader("Research Configuration")
        st.slider("Max Sources", 3, 15, 10, disabled=True)
        st.selectbox("Search Depth", ["basic", "advanced"], index=1, disabled=True)

        st.divider()
        st.header("📚 Research History")

        if st.button("🔄 Refresh History"):
            st.session_state.research_history = st.session_state.memory.get_all_research()

        if st.session_state.research_history:
            for item in st.session_state.research_history[:5]:
                with st.expander(f"🔍 {item['question'][:40]}..."):
                    st.write(f"**Timestamp:** {datetime.fromtimestamp(item['timestamp']).strftime('%Y-%m-%d %H:%M')}")
                    st.write(f"**Sources:** {item['num_sources']}")
                    st.write(item['findings'])
        else:
            st.info("No research history yet.")

        st.divider()
        st.header("🗂️ Memory Management")
        if st.button("🗑️ Clear All Memory"):
            if st.checkbox("Confirm deletion"):
                st.session_state.memory.clear_all()
                st.success("Memory cleared")
                st.rerun()


def render_research_interface():
    st.subheader("🔬 Start New Research")

    question = st.text_area(
        "Enter your research question:",
        height=100,
        placeholder="e.g. How is AI transforming healthcare in Africa?",
    )

    col1, col2 = st.columns([3, 1])
    with col1:
        run_button = st.button("🚀 Start Research", type="primary", use_container_width=True)
    with col2:
        stream_mode = st.checkbox("Stream", value=True)

    if run_button and question:
        with st.spinner("🔍 Researching..."):
            try:
                if stream_mode:
                    progress = st.progress(0)
                    status = st.empty()

                    step = 0
                    for update in run_research_stream(question):
                        state = update[list(update.keys())[0]]
                        step += 1
                        progress.progress(min(step / 6, 1.0))
                        status.info(state.get("status", "Working..."))

                        if state.get("status") == "COMPLETE":
                            st.session_state.current_research = state
                            break
                else:
                    st.session_state.current_research = run_research(question)

                st.success("Research complete")

            except Exception as e:
                st.error(str(e))


def render_results():
    result = st.session_state.current_research
    if not result:
        return

    st.divider()
    st.header("📊 Research Results")

    confidence = result.get("confidence", "MEDIUM")
    st.markdown(
        f'<p class="confidence-{confidence.lower()}">Confidence: {confidence}</p>',
        unsafe_allow_html=True,
    )

    st.subheader("📝 Findings")
    st.markdown(result.get("findings", ""))

    sources = result.get("sources", [])
    if sources:
        st.subheader(f"📚 Sources ({len(sources)})")
        for i, s in enumerate(sources, 1):
            with st.expander(f"{i}. {s.get('title', 'Untitled')}"):
                st.write(s.get("url", ""))

    st.subheader("💾 Export")
    col1, col2 = st.columns(2)

    with col1:
        md_content = f"""# Research Report: {result.get('question', '')}

## Findings
{result.get('findings', '')}

## Sources
{''.join([f"{i}. {s.get('title', '')} - {s.get('url', '')}\n" for i, s in enumerate(sources, 1)])}

---
Generated by ResearchMind AI | {datetime.now().strftime('%Y-%m-%d %H:%M')}
"""

        st.download_button(
            "📄 Download Markdown",
            md_content,
            file_name="research_report.md",
            mime="text/markdown",
        )

    with col2:
        st.download_button(
            "📋 Download JSON",
            json.dumps(result, indent=2, default=str),
            file_name="research_report.json",
            mime="application/json",
        )

# -------------------------------------------------------------------
# Main
# -------------------------------------------------------------------

def main():
    try:
        validate_config()
        initialize_session_state()
        render_header()
        render_sidebar()
        render_research_interface()
        render_results()

        st.divider()
        st.markdown(
            """
            <div style='text-align:center; color:#666;'>
                <p>LangGraph • Groq • Qdrant</p>
                <p>Portfolio project demonstrating autonomous AI agents</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    except ValueError as e:
        st.error("Configuration error")
        st.code(
            """
Create a .env file in the project root:

GROQ_API_KEY=your_key_here
TAVILY_API_KEY=your_key_here
            """
        )


if __name__ == "__main__":
    main()
