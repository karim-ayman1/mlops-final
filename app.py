"""
FastAPI Backend Server
Main API for the Research Assistant
"""
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import uvicorn

# Import modules
from graph import run_agent
from tools import (
    search_arxiv, 
    download_and_extract_paper,
    extract_uploaded_paper,
    generate_paper_statistics,
    create_comparison_graph
)
from storage import save_uploaded_file, get_file_path

app = FastAPI(
    title="Research Assistant API", 
    version="1.0.0",
    description="AI-powered research assistant for academic papers"
)

# CORS middleware - allow all origins for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Request Models
# ============================================================================

class SearchRequest(BaseModel):
    query: str
    max_results: int = 5


class AnalyzeRequest(BaseModel):
    paper_url: Optional[str] = None
    file_path: Optional[str] = None


class CompareRequest(BaseModel):
    paper_urls: List[str]


class ChatRequest(BaseModel):
    query: str
    session_id: Optional[str] = None
    uploaded_file: Optional[str] = None


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/")
def root():
    """API root endpoint with information"""
    return {
        "message": "Research Assistant API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "search": "POST /search - Search ArXiv papers",
            "analyze": "POST /analyze - Analyze a paper",
            "compare": "POST /compare - Compare multiple papers",
            "upload": "POST /upload - Upload a PDF",
            "chat": "POST /chat - Chat with assistant"
        },
        "docs": "/docs"
    }


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "research-assistant"}


@app.post("/search")
async def search_papers(request: SearchRequest):
    """
    Search for papers on ArXiv
    
    Args:
        request: SearchRequest with query and max_results
        
    Returns:
        Dictionary with success status and papers list
    """
    try:
        result = search_arxiv.invoke({
            "query": request.query, 
            "max_results": request.max_results
        })
        
        return {
            "success": True,
            "papers": result,
            "count": len(result)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/analyze")
async def analyze_paper(request: AnalyzeRequest):
    """
    Analyze a paper by URL or uploaded file
    
    Args:
        request: AnalyzeRequest with paper_url or file_path
        
    Returns:
        Dictionary with analysis results and summary
    """
    try:
        paper_data = None
        
        if request.paper_url:
            # Download and extract from URL
            paper_data = download_and_extract_paper.invoke({
                "pdf_url": request.paper_url
            })
            
            if "error" in paper_data:
                raise HTTPException(status_code=400, detail=paper_data["error"])
            
        elif request.file_path:
            # Extract uploaded file
            paper_data = extract_uploaded_paper.invoke({
                "file_path": request.file_path
            })
            
            if "error" in paper_data:
                raise HTTPException(status_code=400, detail=paper_data["error"])
        else:
            raise HTTPException(
                status_code=400, 
                detail="Provide either paper_url or file_path"
            )
        
        # Use agent to analyze and summarize
        query = f"""Analyze this research paper and provide a comprehensive summary:

Text excerpt: {paper_data['text'][:4000]}

Provide:
1. Main topic and research question
2. Methodology used
3. Key findings and results
4. Main contributions
5. Conclusion

Be clear and concise."""
        
        result = run_agent(query)
        
        # Extract AI response - get the last text message from assistant
        messages = result.get("messages", [])
        summary = ""
        
        for msg in reversed(messages):
            if hasattr(msg, "content") and isinstance(msg.content, str):
                # Skip if it's just tool usage confirmation
                if len(msg.content) > 100 and not msg.content.startswith("I'll") and not msg.content.startswith("Let me"):
                    summary = msg.content
                    break
        
        if not summary:
            summary = "Analysis completed. The paper has been processed successfully."
        
        return {
            "success": True,
            "paper_data": {
                "num_pages": paper_data.get("num_pages"),
                "url": paper_data.get("url") if request.paper_url else None,
                "file_path": paper_data.get("file_path") if request.file_path else None
            },
            "summary": summary
        }
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/compare")
async def compare_papers(request: CompareRequest):
    """
    Compare multiple papers
    
    Args:
        request: CompareRequest with list of paper URLs
        
    Returns:
        Dictionary with comparison analysis, statistics, and graphs
    """
    try:
        papers = []
        
        # Fetch papers (limit to 5)
        for idx, url in enumerate(request.paper_urls[:5]):
            try:
                paper_data = download_and_extract_paper.invoke({"pdf_url": url})
                if "error" not in paper_data:
                    papers.append({
                        "title": f"Paper {idx + 1}",
                        "url": url,
                        "text": paper_data.get("text", ""),
                        "pages": paper_data.get("num_pages", 0),
                        "authors": [],
                        "published": "2020"
                    })
            except:
                continue
        
        if len(papers) < 2:
            raise HTTPException(
                status_code=400, 
                detail=f"Need at least 2 valid papers to compare. Only found {len(papers)} valid papers."
            )
        
        # Generate comparison using agent
        papers_text = "\n\n".join([
            f"Paper {i+1} (first 2000 chars):\n{p['text'][:2000]}" 
            for i, p in enumerate(papers)
        ])
        
        query = f"""Compare these {len(papers)} research papers:

{papers_text}

Provide a structured comparison covering:
1. Research topics and objectives
2. Methodologies used
3. Key findings and results
4. Similarities between papers
5. Key differences and unique contributions
6. Overall synthesis

Be specific and analytical."""
        
        result = run_agent(query)
        
        # Get statistics
        stats = generate_paper_statistics.invoke({"papers": papers})
        
        # Create graph
        graph_img = create_comparison_graph.invoke({
            "papers_data": papers,
            "metric": "authors"
        })
        
        # Extract comparison text - get substantive response
        messages = result.get("messages", [])
        comparison = ""
        
        for msg in reversed(messages):
            if hasattr(msg, "content") and isinstance(msg.content, str):
                if len(msg.content) > 100:
                    comparison = msg.content
                    break
        
        if not comparison:
            comparison = f"Comparison of {len(papers)} papers completed."
        
        return {
            "success": True,
            "comparison": comparison,
            "statistics": stats,
            "graph": graph_img,
            "papers_analyzed": len(papers)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/upload")
async def upload_paper(file: UploadFile = File(...)):
    """
    Upload a PDF paper
    
    Args:
        file: UploadFile containing the PDF
        
    Returns:
        Dictionary with success status and file info
    """
    try:
        # Validate file type
        if not file.filename.endswith('.pdf'):
            raise HTTPException(
                status_code=400, 
                detail="Only PDF files are allowed"
            )
        
        # Save file
        file_path = save_uploaded_file(file.file, file.filename)
        
        return {
            "success": True,
            "filename": file.filename,
            "file_path": file_path,
            "message": "File uploaded successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat")
async def chat(request: ChatRequest):
    """
    General chat endpoint using the agent
    
    Args:
        request: ChatRequest with query and optional context
        
    Returns:
        Dictionary with agent response and tool results
    """
    try:
        # Run the agent
        result = run_agent(
            query=request.query,
            uploaded_file=request.uploaded_file
        )
        
        # Extract response
        messages = result.get("messages", [])
        response = ""
        tool_results = []
        
        for msg in messages:
            if hasattr(msg, "content"):
                if isinstance(msg.content, str):
                    response = msg.content
                elif isinstance(msg.content, list):
                    for item in msg.content:
                        if isinstance(item, dict):
                            tool_results.append(item)
        
        return {
            "success": True,
            "response": response or "I processed your request.",
            "tool_results": tool_results,
            "state": {
                "papers": result.get("papers", []),
                "summaries": result.get("summaries", [])
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == "__main__":
    print("=" * 70)
    print("🚀 Starting Research Assistant API...")
    print("=" * 70)
    print("📚 API Documentation: http://localhost:8000/docs")
    print("🏥 Health Check: http://localhost:8000/health")
    print("🌐 API Root: http://localhost:8000")
    print("=" * 70)
    
    uvicorn.run(app, host="0.0.0.0", port=8000)