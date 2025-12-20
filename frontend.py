"""
Streamlit Frontend for Research Assistant
User interface for interacting with the research assistant
"""
import streamlit as st
import requests
import base64

# ============================================================================
# Configuration
# ============================================================================

API_URL = "http://localhost:8000"

st.set_page_config(
    page_title="Research Assistant",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# Session State Initialization
# ============================================================================

if "papers" not in st.session_state:
    st.session_state.papers = []
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "uploaded_file_path" not in st.session_state:
    st.session_state.uploaded_file_path = None


# ============================================================================
# API Functions
# ============================================================================

def check_api_health():
    """Check if API is running"""
    try:
        response = requests.get(f"{API_URL}/health", timeout=2)
        return response.status_code == 200
    except:
        return False


def search_papers(query, max_results=5):
    """Search for papers via API"""
    try:
        response = requests.post(
            f"{API_URL}/search",
            json={"query": query, "max_results": max_results},
            timeout=30
        )
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        st.error(f"Search Error: {e}")
    return None


def analyze_paper(paper_url=None, file_path=None):
    """Analyze a paper via API"""
    try:
        response = requests.post(
            f"{API_URL}/analyze",
            json={"paper_url": paper_url, "file_path": file_path},
            timeout=60
        )
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        st.error(f"Analysis Error: {e}")
    return None


def compare_papers(paper_urls):
    """Compare papers via API"""
    try:
        response = requests.post(
            f"{API_URL}/compare",
            json={"paper_urls": paper_urls},
            timeout=90
        )
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        st.error(f"Comparison Error: {e}")
    return None


def upload_file(file):
    """Upload a PDF file"""
    try:
        files = {"file": (file.name, file, "application/pdf")}
        response = requests.post(
            f"{API_URL}/upload", 
            files=files,
            timeout=30
        )
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        st.error(f"Upload Error: {e}")
    return None


def chat_with_agent(query, uploaded_file=None):
    """Chat with the agent"""
    try:
        response = requests.post(
            f"{API_URL}/chat",
            json={"query": query, "uploaded_file": uploaded_file},
            timeout=60
        )
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        st.error(f"Chat Error: {e}")
    return None


# ============================================================================
# Check API Status
# ============================================================================

if not check_api_health():
    st.error("⚠️ Backend API is not running!")
    st.markdown("""
    **Please start the backend first:**
    ```bash
    python app.py
    ```
    """)
    st.stop()


# ============================================================================
# Header
# ============================================================================

st.title("📚 Research Assistant")
st.markdown("*AI-powered research tool - Search, Analyze, and Compare Academic Papers*")


# ============================================================================
# Sidebar
# ============================================================================

with st.sidebar:
    st.header("📋 Menu")
    
    mode = st.radio(
        "Select Mode:",
        [
            "🔍 Search Papers", 
            "📄 Upload & Analyze", 
            "📊 Compare Papers", 
            "💬 Chat Assistant"
        ],
        label_visibility="collapsed"
    )
    
    st.markdown("---")
    st.markdown("### 📖 About")
    st.info("""
    **Features:**
    - 🔍 Search ArXiv papers
    - 📄 Upload & analyze PDFs
    - 📊 Compare multiple papers
    - 💬 AI chat assistant
    - 📈 Generate visualizations
    """)
    
    st.markdown("---")
    st.markdown("### ⚙️ Status")
    if check_api_health():
        st.success("✅ API Connected")
    else:
        st.error("❌ API Disconnected")
    
    st.markdown("---")
    st.caption("Powered by Ollama Qwen3:4b + LangGraph")


# ============================================================================
# Main Content - Search Papers
# ============================================================================

if mode == "🔍 Search Papers":
    st.header("🔍 Search Academic Papers")
    
    col1, col2 = st.columns([3, 1])
    with col1:
        search_query = st.text_input(
            "Research Topic:", 
            placeholder="e.g., machine learning, quantum computing, transformers"
        )
    with col2:
        max_results = st.number_input("Max Results", min_value=1, max_value=10, value=5)
    
    if st.button("🔎 Search", type="primary", use_container_width=True):
        if search_query:
            with st.spinner("Searching ArXiv..."):
                results = search_papers(search_query, max_results)
                
                if results and results.get("success"):
                    st.session_state.papers = results.get("papers", [])
                    st.success(f"✅ Found {results.get('count', 0)} papers!")
                else:
                    st.error("❌ Search failed. Please try again.")
        else:
            st.warning("⚠️ Please enter a search query.")
    
    # Display results
    if st.session_state.papers:
        st.markdown("---")
        st.subheader(f"📄 Search Results ({len(st.session_state.papers)} papers)")
        
        for idx, paper in enumerate(st.session_state.papers):
            if "error" in paper:
                continue
                
            with st.expander(f"**{idx+1}. {paper.get('title', 'Unknown')}**"):
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.markdown(f"**👥 Authors:** {', '.join(paper.get('authors', [])[:3])}")
                    if len(paper.get('authors', [])) > 3:
                        st.markdown(f"*...and {len(paper.get('authors', [])) - 3} more*")
                    st.markdown(f"**📅 Published:** {paper.get('published', 'Unknown')}")
                    st.markdown(f"**🏷️ Category:** {paper.get('primary_category', 'Unknown')}")
                
                with col2:
                    if st.button("📊 Analyze", key=f"analyze_{idx}", use_container_width=True):
                        with st.spinner("Analyzing paper..."):
                            result = analyze_paper(paper_url=paper.get('pdf_url'))
                            if result and result.get("success"):
                                st.markdown("### 📝 Summary")
                                st.write(result.get("summary", "No summary available"))
                    
                    st.link_button("📄 View PDF", paper.get('pdf_url', '#'), use_container_width=True)
                
                st.markdown("---")
                st.markdown(f"**📋 Abstract:**")
                st.write(paper.get('summary', 'No abstract available')[:400] + "...")


# ============================================================================
# Main Content - Upload & Analyze
# ============================================================================

elif mode == "📄 Upload & Analyze":
    st.header("📄 Upload & Analyze Paper")
    
    st.info("📤 Upload a PDF paper to get AI-powered analysis and summary")
    
    uploaded_file = st.file_uploader("Choose a PDF file", type=['pdf'])
    
    if uploaded_file is not None:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("📁 File", uploaded_file.name)
        with col2:
            st.metric("💾 Size", f"{uploaded_file.size / 1024:.1f} KB")
        with col3:
            st.metric("📝 Type", "PDF")
        
        if st.button("🚀 Upload & Analyze", type="primary", use_container_width=True):
            with st.spinner("Uploading file..."):
                upload_result = upload_file(uploaded_file)
                
                if upload_result and upload_result.get("success"):
                    st.success("✅ File uploaded successfully!")
                    file_path = upload_result.get("file_path")
                    st.session_state.uploaded_file_path = file_path
                    
                    with st.spinner("Analyzing paper... This may take a moment."):
                        analysis = analyze_paper(file_path=file_path)
                        
                        if analysis and analysis.get("success"):
                            st.markdown("---")
                            st.markdown("### 📊 Analysis Results")
                            
                            paper_data = analysis.get("paper_data", {})
                            
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric("📄 Pages", paper_data.get("num_pages", "N/A"))
                            with col2:
                                st.metric("✅ Status", "Analyzed")
                            with col3:
                                st.metric("📁 Stored", "Yes")
                            
                            st.markdown("### 📝 AI Summary")
                            st.write(analysis.get("summary", "No summary available"))
                        else:
                            st.error("❌ Analysis failed. Please try again.")
                else:
                    st.error("❌ Upload failed. Please check the file and try again.")


# ============================================================================
# Main Content - Compare Papers
# ============================================================================

elif mode == "📊 Compare Papers":
    st.header("📊 Compare Multiple Papers")
    
    st.info("📊 Compare 2-5 papers to see differences in methodology, results, and more")
    
    # Manual URL input
    st.subheader("Enter Paper URLs")
    num_papers = st.number_input("Number of papers to compare", min_value=2, max_value=5, value=2)
    
    paper_urls = []
    for i in range(num_papers):
        url = st.text_input(
            f"Paper {i+1} URL", 
            key=f"url_{i}", 
            placeholder="https://arxiv.org/pdf/..."
        )
        if url:
            paper_urls.append(url)
    
    # Select from searched papers
    if st.session_state.papers:
        st.subheader("Or Select from Previously Searched Papers")
        selected_indices = st.multiselect(
            "Choose papers to compare:",
            range(len(st.session_state.papers)),
            format_func=lambda x: f"{x+1}. {st.session_state.papers[x].get('title', 'Unknown')[:60]}..."
        )
        
        for idx in selected_indices:
            url = st.session_state.papers[idx].get("pdf_url")
            if url and url not in paper_urls:
                paper_urls.append(url)
    
    st.markdown(f"**Selected Papers:** {len(paper_urls)}")
    
    if st.button("📊 Compare Papers", type="primary", use_container_width=True, disabled=len(paper_urls) < 2):
        if len(paper_urls) >= 2:
            with st.spinner("Comparing papers... This may take a minute."):
                comparison = compare_papers(paper_urls[:5])
                
                if comparison and comparison.get("success"):
                    st.markdown("---")
                    st.markdown("### 📊 Comparison Results")
                    
                    st.write(comparison.get("comparison", "Comparison completed"))
                    
                    # Statistics
                    stats = comparison.get("statistics", {})
                    if stats:
                        st.markdown("### 📈 Statistics")
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("📚 Papers Analyzed", stats.get("paper_count", 0))
                        with col2:
                            authors = stats.get("author_counts", [])
                            if authors:
                                avg = sum(authors) / len(authors)
                                st.metric("👥 Avg Authors", f"{avg:.1f}")
                        with col3:
                            years = stats.get("years", {})
                            st.metric("📅 Different Years", len(years))
                    
                    # Graph
                    graph_data = comparison.get("graph")
                    if graph_data and not graph_data.startswith("Error"):
                        st.markdown("### 📊 Visualization")
                        try:
                            st.image(base64.b64decode(graph_data))
                        except:
                            st.warning("Could not display graph")
                else:
                    st.error("❌ Comparison failed. Please check your URLs and try again.")
        else:
            st.warning("⚠️ Please provide at least 2 paper URLs to compare.")


# ============================================================================
# Main Content - Chat Assistant
# ============================================================================

elif mode == "💬 Chat Assistant":
    st.header("💬 Chat with Research Assistant")
    
    st.markdown("💡 Ask questions about papers, request analysis, or get research help!")
    
    # Display chat history
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.write(message["content"])
    
    # Chat input
    user_input = st.chat_input("Ask me anything about research papers...")
    
    if user_input:
        # Add user message
        st.session_state.chat_history.append({"role": "user", "content": user_input})
        
        with st.chat_message("user"):
            st.write(user_input)
        
        # Get response
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                response = chat_with_agent(
                    user_input,
                    uploaded_file=st.session_state.uploaded_file_path
                )
                
                if response and response.get("success"):
                    assistant_message = response.get("response", "I couldn't process that request.")
                    st.write(assistant_message)
                    
                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": assistant_message
                    })
                    
                    # Show tool results if any
                    tool_results = response.get("tool_results", [])
                    if tool_results:
                        with st.expander("🔧 Tool Results"):
                            st.json(tool_results)
                else:
                    error_msg = "❌ Failed to get response. Please try again."
                    st.error(error_msg)
                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": error_msg
                    })


# ============================================================================
# Footer
# ============================================================================

st.markdown("---")
col1, col2, col3 = st.columns(3)
with col1:
    st.markdown("🤖 **Powered by Ollama Qwen3:4b**")
with col2:
    st.markdown("🔗 **LangGraph + FastAPI**")
with col3:
    st.markdown("🎨 **Built with Streamlit**")