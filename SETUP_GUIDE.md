# 🚀 Complete Setup Guide for ResearchMind AI

This guide will walk you through setting up the project from scratch, even if you're new to some of the technologies.

## 📋 Table of Contents

1. [System Requirements](#system-requirements)
2. [Getting API Keys](#getting-api-keys)
3. [Installation Steps](#installation-steps)
4. [Troubleshooting](#troubleshooting)
5. [Testing](#testing)
6. [Deployment](#deployment)

---

## 1. System Requirements

### Minimum Requirements
- **OS**: Windows 10+, macOS 10.14+, or Linux
- **Python**: 3.9 or higher
- **RAM**: 4GB minimum, 8GB recommended
- **Disk Space**: 2GB free space
- **Internet**: Required for API calls

### Check Your Python Version

```bash
python --version
# Should show Python 3.9.x or higher

# If it shows 2.x or command not found:
# - Windows: Download from python.org
# - macOS: brew install python3
# - Linux: sudo apt install python3.9
```

---

## 2. Getting API Keys (100% FREE)

### Step 1: Groq API Key (LLM)

1. **Go to**: https://console.groq.com
2. **Sign up** with email or Google account
3. **Navigate to**: API Keys section (left sidebar)
4. **Click**: "Create API Key"
5. **Copy** the key (starts with `gsk_...`)
6. **Important**: Save it somewhere safe - you won't see it again!

**Limits**: Free tier includes 14,400 requests/day (plenty for development)

### Step 2: Tavily API Key (Search)

1. **Go to**: https://tavily.com
2. **Sign up** with email
3. **Navigate to**: Dashboard
4. **Copy** your API key
5. **Save it** securely

**Limits**: Free tier includes 1,000 searches/month

### Alternative: SearXNG (If Tavily Doesn't Work)

If you can't get Tavily, you can use free SearXNG:

```python
# In src/agent/tools.py, replace Tavily with:
import requests

def web_search(query, num_results=5):
    response = requests.get(
        "https://searx.be/search",
        params={"q": query, "format": "json"}
    )
    return response.json()["results"][:num_results]
```

---

## 3. Installation Steps

### Step 1: Clone or Download

**Option A: Using Git**
```bash
git clone https://github.com/yourusername/research-agent.git
cd research-agent
```

**Option B: Download ZIP**
1. Download ZIP from GitHub
2. Extract to a folder
3. Open terminal in that folder

### Step 2: Create Virtual Environment

**Why**: Keeps project dependencies isolated from your system Python

```bash
# Create virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate

# You should see (venv) in your terminal prompt
```

**Troubleshooting**:
- If `python` doesn't work, try `python3`
- If activation fails on Windows, try: `Set-ExecutionPolicy Unrestricted -Scope Process`

### Step 3: Install Dependencies

```bash
# Upgrade pip first (important!)
pip install --upgrade pip

# Install all requirements
pip install -r requirements.txt

# This will take 2-5 minutes
# You'll see packages installing (numpy, torch, langchain, etc.)
```

**Common Issues**:

**Issue**: "Could not find a version that satisfies the requirement..."
**Fix**: Make sure you're using Python 3.9+

**Issue**: Torch installation takes forever
**Fix**: Install CPU-only version first:
```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

**Issue**: Permission denied on macOS/Linux
**Fix**: Don't use sudo! Make sure virtual environment is activated

### Step 4: Configure Environment Variables

```bash
# Create .env file
# On Windows (PowerShell):
New-Item .env

# On macOS/Linux:
touch .env

# Edit .env and add:
GROQ_API_KEY=your_groq_key_here
TAVILY_API_KEY=your_tavily_key_here
```

**Alternative**: Create `.env` manually with any text editor

### Step 5: Verify Installation

```bash
# Run verification script
python -c "from src.config import validate_config; validate_config(); print('✅ Configuration valid!')"
```

**Expected Output**:
```
✅ Configuration valid!
```

**If you see errors**:
- Check API keys are correct (no extra spaces)
- Ensure .env file is in project root
- Verify all dependencies installed

---

## 4. Running the Application

### Method 1: Streamlit UI (Recommended)

```bash
streamlit run app.py
```

**What happens**:
1. Terminal shows: "You can now view your Streamlit app in your browser"
2. Browser opens automatically to http://localhost:8501
3. You see the ResearchMind interface

**Troubleshooting**:
- **Port already in use**: Add `--server.port 8502` to command
- **Browser doesn't open**: Manually go to http://localhost:8501
- **Module not found**: Ensure virtual environment is activated

### Method 2: Python Script

Create `test_research.py`:

```python
from src.agent.graph import run_research

# Test simple research
result = run_research("What is machine learning?")

print("=== FINDINGS ===")
print(result["findings"])
print(f"\n=== SOURCES: {len(result['sources'])} ===")
for i, source in enumerate(result["sources"][:3], 1):
    print(f"{i}. {source['title']}")
    print(f"   {source['url']}")
```

Run it:
```bash
python test_research.py
```

---

## 5. Testing Your Setup

### Quick Tests

**Test 1: Memory System**
```python
from src.memory.vector_store import ResearchMemory

memory = ResearchMemory()
stats = memory.get_stats()
print(f"Memory initialized: {stats['total_research_items']} items")
```

**Test 2: Search Tool**
```python
from src.agent.tools import ResearchTools

tools = ResearchTools()
results = tools.web_search("artificial intelligence")
print(f"Found {len(results)} results")
print(f"Top result: {results[0]['title']}")
```

**Test 3: LLM Connection**
```python
from langchain_groq import ChatGroq
from src.config import GROQ_API_KEY, LLM_MODEL

llm = ChatGroq(api_key=GROQ_API_KEY, model_name=LLM_MODEL)
response = llm.invoke("Say hello!")
print(response.content)
```

### Run Full Test Suite

```bash
# Install pytest if not already
pip install pytest pytest-cov

# Run tests
pytest tests/ -v

# With coverage report
pytest --cov=src tests/
```

---

## 6. Troubleshooting Common Issues

### Issue: "GROQ_API_KEY not found"

**Fix**:
```bash
# Check .env file exists
ls -la .env  # macOS/Linux
dir .env     # Windows

# Verify contents
cat .env     # macOS/Linux
type .env    # Windows

# Ensure format (no quotes needed):
GROQ_API_KEY=gsk_xxxxxxxxxxxxx
TAVILY_API_KEY=tvly-xxxxxxxxxxxxx
```

### Issue: "Rate limit exceeded"

**Cause**: Too many API requests
**Fix**:
- Wait 1 minute and try again
- Groq free tier: 14,400/day
- Tavily free tier: 1,000/month

### Issue: "Vector store initialization failed"

**Fix**:
```bash
# Delete old vector store
rm -rf qdrant_storage  # macOS/Linux
rmdir /s qdrant_storage  # Windows

# Restart application
```

### Issue: Slow performance

**Optimization**:
1. Reduce MAX_SEARCH_RESULTS in config.py
2. Use smaller embedding model (optional)
3. Clear memory periodically

### Issue: Search returns no results

**Checklist**:
- [ ] Check internet connection
- [ ] Verify Tavily API key is valid
- [ ] Try different search query
- [ ] Check Tavily dashboard for quota

---

## 7. Deployment Options

### Option 1: Streamlit Community Cloud (FREE)

1. Push code to GitHub
2. Go to https://streamlit.io/cloud
3. Click "New app"
4. Select your repository
5. Add secrets (API keys) in settings
6. Deploy!

**Secrets format**:
```toml
GROQ_API_KEY = "your_key"
TAVILY_API_KEY = "your_key"
```

### Option 2: Railway (FREE tier available)

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login
railway login

# Deploy
railway up
```

### Option 3: Docker

```dockerfile
# Create Dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.port=8501"]
```

```bash
# Build and run
docker build -t research-agent .
docker run -p 8501:8501 --env-file .env research-agent
```

---

## 8. Next Steps

Once everything is working:

### For Learning:
1. Read through `src/agent/graph.py` to understand workflow
2. Modify prompts in `src/agent/prompts.py`
3. Add custom tools to `src/agent/tools.py`
4. Experiment with different LLM models

### For Portfolio:
1. Add custom features (PDF upload, fact-checking)
2. Improve UI design
3. Create video demo
4. Write blog post about your implementation
5. Present it in tech meetups

### For Job Applications:
1. Deploy publicly (Streamlit Cloud)
2. Create detailed project write-up
3. Add to resume with metrics:
   - "Built autonomous AI agent using LangGraph"
   - "Implemented RAG system with Qdrant vector DB"
   - "Achieved 85% user satisfaction in testing"

---

## 9. Getting Help

**If stuck**:

1. Check error message carefully
2. Search error on Google/Stack Overflow
3. Review this guide again
4. Check GitHub Issues (create one if needed)
5. Ask on:
   - LangChain Discord
   - r/LocalLLaMA subreddit
   - AI/ML Discord servers

**Remember**: Every error is a learning opportunity! The debugging process teaches you more than when everything works first try.

---

## 10. Verification Checklist

Before considering setup complete:

- [ ] Virtual environment activated
- [ ] All dependencies installed
- [ ] .env file created with valid API keys
- [ ] Streamlit app runs without errors
- [ ] Can complete a simple research query
- [ ] Memory system stores and retrieves
- [ ] Can export results
- [ ] Tests pass (if running pytest)

---

**Congratulations!** 🎉 You now have a working AI research agent!

Time to start customizing and making it your own. Good luck!