"""
Research Assistant Tools - Python 3.12 Compatible
Direct ArXiv API implementation without arxiv package
"""
import requests
import xml.etree.ElementTree as ET
from PyPDF2 import PdfReader
from io import BytesIO
from typing import List, Dict
from langchain_core.tools import tool
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import io
import base64
from datetime import datetime


@tool
def search_arxiv(query: str, max_results: int = 5) -> List[Dict]:
    """Search for papers on ArXiv based on a query using direct API.
    
    Args:
        query: Search query for papers
        max_results: Maximum number of results to return
        
    Returns:
        List of paper dictionaries with metadata
    """
    try:
        # ArXiv API URL
        base_url = 'http://export.arxiv.org/api/query?'
        search_query = f'search_query=all:{query}&start=0&max_results={max_results}'
        
        response = requests.get(base_url + search_query, timeout=10)
        response.raise_for_status()
        
        # Parse XML response
        root = ET.fromstring(response.content)
        
        # Namespace for ArXiv API
        ns = {
            'atom': 'http://www.w3.org/2005/Atom',
            'arxiv': 'http://arxiv.org/schemas/atom'
        }
        
        papers = []
        for entry in root.findall('atom:entry', ns):
            # Extract title
            title_elem = entry.find('atom:title', ns)
            title = title_elem.text.strip().replace('\n', ' ') if title_elem is not None else "Unknown"
            
            # Extract authors
            authors = []
            for author in entry.findall('atom:author', ns):
                name_elem = author.find('atom:name', ns)
                if name_elem is not None:
                    authors.append(name_elem.text)
            
            # Extract summary
            summary_elem = entry.find('atom:summary', ns)
            summary = summary_elem.text.strip() if summary_elem is not None else ""
            
            # Extract published date
            published_elem = entry.find('atom:published', ns)
            published = published_elem.text[:10] if published_elem is not None else "Unknown"
            
            # Extract PDF link
            pdf_url = ""
            for link in entry.findall('atom:link', ns):
                if link.get('title') == 'pdf':
                    pdf_url = link.get('href')
                    break
            
            # Extract ID
            id_elem = entry.find('atom:id', ns)
            entry_id = id_elem.text if id_elem is not None else ""
            
            # Extract categories
            categories = []
            primary_category = ""
            for category in entry.findall('atom:category', ns):
                cat_term = category.get('term')
                if cat_term:
                    categories.append(cat_term)
            
            primary_cat_elem = entry.find('arxiv:primary_category', ns)
            if primary_cat_elem is not None:
                primary_category = primary_cat_elem.get('term', '')
            elif categories:
                primary_category = categories[0]
            
            paper = {
                "title": title,
                "authors": authors,
                "summary": summary,
                "published": published,
                "pdf_url": pdf_url,
                "entry_id": entry_id,
                "categories": categories,
                "primary_category": primary_category
            }
            papers.append(paper)
        
        return papers if papers else [{"error": "No papers found"}]
        
    except Exception as e:
        return [{"error": str(e)}]


@tool
def download_and_extract_paper(pdf_url: str) -> Dict:
    """Download a paper PDF and extract its text content.
    
    Args:
        pdf_url: URL to the PDF file
        
    Returns:
        Dictionary with extracted text and metadata
    """
    try:
        response = requests.get(pdf_url, timeout=30)
        response.raise_for_status()
        
        pdf_file = BytesIO(response.content)
        reader = PdfReader(pdf_file)
        
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        
        return {
            "text": text[:10000],  # Limit to first 10k chars
            "num_pages": len(reader.pages),
            "url": pdf_url
        }
    except Exception as e:
        return {"error": str(e)}


@tool
def extract_uploaded_paper(file_path: str) -> Dict:
    """Extract text from an uploaded PDF paper.
    
    Args:
        file_path: Path to the uploaded PDF file
        
    Returns:
        Dictionary with extracted text and metadata
    """
    try:
        reader = PdfReader(file_path)
        
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        
        return {
            "text": text[:10000],
            "num_pages": len(reader.pages),
            "file_path": file_path
        }
    except Exception as e:
        return {"error": str(e)}


@tool
def analyze_paper_structure(paper_text: str) -> Dict:
    """Analyze the structure of a paper (sections, key points).
    
    Args:
        paper_text: Full or partial text of the paper
        
    Returns:
        Dictionary with structural analysis
    """
    common_sections = [
        "abstract", "introduction", "methodology", "methods",
        "results", "discussion", "conclusion", "references"
    ]
    
    text_lower = paper_text.lower()
    found_sections = []
    
    for section in common_sections:
        if section in text_lower:
            found_sections.append(section)
    
    return {
        "detected_sections": found_sections,
        "word_count": len(paper_text.split()),
        "char_count": len(paper_text)
    }


@tool
def generate_paper_statistics(papers: List[Dict]) -> Dict:
    """Generate statistics for comparison across multiple papers.
    
    Args:
        papers: List of paper dictionaries with summaries
        
    Returns:
        Dictionary with statistical data for visualization
    """
    try:
        stats = {
            "paper_count": len(papers),
            "years": {},
            "categories": {},
            "author_counts": []
        }
        
        for paper in papers:
            year = paper.get("published", "Unknown")[:4]
            stats["years"][year] = stats["years"].get(year, 0) + 1
            
            category = paper.get("primary_category", "Unknown")
            stats["categories"][category] = stats["categories"].get(category, 0) + 1
            
            author_count = len(paper.get("authors", []))
            stats["author_counts"].append(author_count)
        
        return stats
    except Exception as e:
        return {"error": str(e)}


@tool
def create_comparison_graph(papers_data: List[Dict], metric: str = "citations") -> str:
    """Create a comparison graph for papers.
    
    Args:
        papers_data: List of papers with data to compare
        metric: Metric to compare (citations, year, etc.)
        
    Returns:
        Base64 encoded image string
    """
    try:
        fig, ax = plt.subplots(figsize=(10, 6))
        
        titles = [p.get("title", "Unknown")[:30] + "..." for p in papers_data]
        
        if metric == "authors":
            values = [len(p.get("authors", [])) for p in papers_data]
            ax.bar(range(len(titles)), values)
            ax.set_ylabel("Number of Authors")
        elif metric == "year":
            years = [int(p.get("published", "2000")[:4]) for p in papers_data]
            ax.bar(range(len(titles)), years)
            ax.set_ylabel("Publication Year")
        else:
            values = list(range(1, len(titles) + 1))
            ax.bar(range(len(titles)), values)
            ax.set_ylabel("Paper Index")
        
        ax.set_xticks(range(len(titles)))
        ax.set_xticklabels(titles, rotation=45, ha='right')
        ax.set_title(f"Paper Comparison - {metric.capitalize()}")
        plt.tight_layout()
        
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        buf.seek(0)
        img_str = base64.b64encode(buf.read()).decode()
        plt.close()
        
        return img_str
    except Exception as e:
        return f"Error: {str(e)}"


# List all tools for the agent
tools_list = [
    search_arxiv,
    download_and_extract_paper,
    extract_uploaded_paper,
    analyze_paper_structure,
    generate_paper_statistics,
    create_comparison_graph
]