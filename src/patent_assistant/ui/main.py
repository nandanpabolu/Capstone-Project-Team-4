"""
Streamlit UI for Patent Partners Assistant.

Provides a user-friendly interface for patent search, memo generation, and export.
Implements RAG (Retrieval-Augmented Generation) pipeline.
"""

import streamlit as st
from streamlit_option_menu import option_menu
import requests
import json
import time
import tempfile
import os
from typing import Dict, Any, Optional, List

# API Configuration
API_BASE_URL = "http://localhost:8000"

# RAG Configuration
DEFAULT_RAG_TOP_K = 5  # Number of prior art patents to retrieve for context

# Page configuration
st.set_page_config(
    page_title="Patent Partners Assistant",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for better styling
st.markdown("""
<style>
    .stTextArea textarea {
        font-family: 'Courier New', monospace;
    }
    .success-box {
        padding: 20px;
        border-radius: 5px;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        margin: 10px 0;
    }
    .error-box {
        padding: 20px;
        border-radius: 5px;
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)


def main():
    """Main Streamlit application."""
    
    # Sidebar navigation
    with st.sidebar:
        st.title("🔬 Patent Partners")
        st.caption("Team 4 Capstone Project")
        
        selected = option_menu(
            menu_title="Navigation",
            options=["Invention Memo", "Patent Draft", "Prior Art Search", "About"],
            icons=["file-text", "file-earmark-text", "search", "info-circle"],
            menu_icon="cast",
            default_index=0,
        )
        
        # Show API status in sidebar
        st.divider()
        api_status = check_api_health()
        if api_status["healthy"]:
            st.success("✅ API: Online")
            if api_status.get("ollama_available"):
                st.success("✅ LLM: Ready")
            else:
                st.warning("⚠️ LLM: Unavailable")
        else:
            st.error("❌ API: Offline")
    
    # Main content area
    st.title("Patent Partners Assistant")
    st.caption("Offline AI-powered patent analysis and document generation")
    
    # Check API health
    if not api_status["healthy"]:
        st.error("⚠️ API server is not running. Please start it with `make start` or `./start_servers.sh`")
        st.stop()
    
    # Route to appropriate page
    if selected == "Invention Memo":
        memo_page()
    elif selected == "Patent Draft":
        draft_page()
    elif selected == "Prior Art Search":
        search_page()
    elif selected == "About":
        about_page()


def check_api_health() -> Dict[str, Any]:
    """Check if the API server is running and get status."""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            return {
                "healthy": True,
                "ollama_available": data.get("status") == "healthy",
                "version": data.get("version"),
            }
        return {"healthy": False}
    except requests.exceptions.RequestException:
        return {"healthy": False}


def retrieve_prior_art(query: str, top_k: int = DEFAULT_RAG_TOP_K) -> Dict[str, Any]:
    """
    Retrieve relevant prior art patents for RAG context.
    
    This is the RETRIEVAL step of RAG - it finds similar patents
    to use as context for generation.
    
    Args:
        query: The invention description to search for similar patents
        top_k: Number of prior art results to retrieve
        
    Returns:
        Dict with retrieved chunks and metadata
    """
    try:
        response = requests.post(
            f"{API_BASE_URL}/rag/context",
            json={"query": query, "top_k": top_k},
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            return {
                "success": True,
                "chunks": data.get("chunks", []),
                "patents": data.get("patents", []),
                "num_results": data.get("num_results", 0),
                "num_patents": data.get("num_patents", 0),
                "retrieval_time_ms": data.get("retrieval_time_ms", 0),
            }
        else:
            return {
                "success": False,
                "error": f"Retrieval failed: {response.text}",
                "chunks": [],
                "patents": [],
            }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "chunks": [],
            "patents": [],
        }


def format_chunks_for_api(chunks: List[Dict]) -> List[Dict]:
    """
    Format retrieved chunks into the Passage format expected by the generation API.
    
    Args:
        chunks: Raw chunks from retrieval
        
    Returns:
        List of Passage-formatted dicts for context_chunks
    """
    formatted = []
    for chunk in chunks:
        formatted.append({
            "patent_id": chunk.get("patent_id", ""),
            "section": chunk.get("section", ""),
            "text": chunk.get("text", ""),
            "char_start": chunk.get("char_start", 0),
            "char_end": chunk.get("char_end", 0),
            "score": chunk.get("score", 0.0),
            "title": chunk.get("title", ""),
            "abstract": chunk.get("abstract", ""),
        })
    return formatted


def memo_page():
    """Invention memo generation page with RAG pipeline."""
    st.header("📝 Invention Disclosure Memo")
    
    st.markdown("""
    Generate a comprehensive invention disclosure memo using **RAG** (Retrieval-Augmented Generation).
    The system automatically finds similar patents and uses them as context for better analysis.
    
    **RAG Pipeline:**  
    📝 Your Description → 🔍 Find Similar Patents → 🤖 Generate with Context → 📄 Memo with Citations
    """)
    
    # Two-column layout
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("📥 Input")
        
        # Invention description
        invention_description = st.text_area(
            "Invention Description:",
            placeholder="Describe your invention in detail:\n\n- What problem does it solve?\n- How does it work?\n- What makes it novel?\n- Key features and benefits?\n\nExample: A smart delivery drone system that uses advanced computer vision and machine learning to navigate obstacles in urban environments...",
            height=250,
            key="memo_invention"
        )
        
        # RAG Options
        with st.expander("🔍 Prior Art Retrieval (RAG)", expanded=True):
            enable_rag = st.checkbox(
                "Enable Prior Art Search",
                value=True,
                help="Automatically search for similar patents to use as context"
            )
            
            if enable_rag:
                rag_top_k = st.slider(
                    "Number of prior art references:",
                    min_value=1,
                    max_value=10,
                    value=5,
                    help="More references = more context but longer processing"
                )
                st.caption("💡 The system will find the most similar patents from your database.")
        
        # Generation options
        with st.expander("⚙️ Generation Options"):
            mode = st.radio(
                "Generation Mode:",
                options=["Fast & Concise", "Detailed & Comprehensive"],
                index=0,
                help="Fast: ~60-90s, focused output | Detailed: ~120-180s, attorney-ready depth",
                horizontal=True
            )
            
            mode_value = "fast" if mode == "Fast & Concise" else "detailed"
            
            if mode_value == "fast":
                st.info("⚡ **Fast Mode**: Concise output (~800-1200 words)")
            else:
                st.info("📚 **Detailed Mode**: Comprehensive output (~1500-2500 words)")
            
            temperature = st.slider(
                "Creativity (Temperature):",
                min_value=0.0,
                max_value=1.0,
                value=0.7,
                step=0.1,
                help="Higher values = more creative but less focused"
            )
            
            if mode_value == "fast":
                max_tokens = st.slider(
                    "Maximum Length:",
                    min_value=800,
                    max_value=1500,
                    value=1200,
                    step=100,
                    help="Token limit for fast mode"
                )
            else:
                max_tokens = st.slider(
                    "Maximum Length:",
                    min_value=1500,
                    max_value=3000,
                    value=2000,
                    step=250,
                    help="Token limit for detailed mode"
                )
        
        # Generate button
        generate_clicked = st.button(
            "🚀 Generate Invention Memo",
            type="primary",
            use_container_width=True
        )
    
    with col2:
        st.subheader("📤 Generated Memo")
        
        if generate_clicked:
            if not invention_description or len(invention_description) < 50:
                st.warning("⚠️ Please enter a detailed invention description (at least 50 characters).")
            else:
                prior_art_chunks = []
                retrieved_patents = []
                
                # STEP 1: RETRIEVAL (RAG)
                if enable_rag:
                    with st.spinner("🔍 Step 1/2: Retrieving similar patents..."):
                        retrieval_result = retrieve_prior_art(invention_description, top_k=rag_top_k)
                        
                        if retrieval_result["success"] and retrieval_result["chunks"]:
                            prior_art_chunks = format_chunks_for_api(retrieval_result["chunks"])
                            retrieved_patents = retrieval_result["patents"]
                            st.success(f"✅ Found {retrieval_result['num_patents']} relevant patents ({retrieval_result['retrieval_time_ms']:.0f}ms)")
                            
                            # Show retrieved patents
                            with st.expander(f"📚 Retrieved Prior Art ({len(retrieved_patents)} patents)", expanded=False):
                                for patent in retrieved_patents[:5]:
                                    st.markdown(f"**{patent['patent_id']}**: {patent['title']}")
                                    if patent.get('abstract'):
                                        st.caption(patent['abstract'][:200] + "...")
                                    st.divider()
                        else:
                            st.warning("⚠️ No similar patents found. Generating without prior art context.")
                
                # STEP 2: GENERATION (with context)
                wait_time = "60-90 seconds" if mode_value == "fast" else "120-180 seconds"
                step_label = "Step 2/2" if enable_rag else "Generating"
                with st.spinner(f"🤖 {step_label}: Generating memo... ({wait_time})"):
                    result = generate_memo(
                        invention_description=invention_description,
                        prior_art_chunks=prior_art_chunks,
                        temperature=temperature,
                        max_tokens=max_tokens,
                        mode=mode_value
                    )
                
                if result["success"]:
                    st.success(f"✅ Memo generated in {result['time_seconds']:.1f} seconds!")
                    
                    # Show RAG indicator
                    if prior_art_chunks:
                        st.info(f"🔗 **RAG Context**: Generated using {len(retrieved_patents)} prior art references")
                    
                    st.markdown("---")
                    st.markdown(result["memo"])
                    
                    # Download buttons
                    col_dl1, col_dl2 = st.columns(2)
                    with col_dl1:
                        st.download_button(
                            label="📥 Download as Text",
                            data=result["memo"],
                            file_name="invention_memo.txt",
                            mime="text/plain",
                            use_container_width=True,
                        )
                    
                    with col_dl2:
                        pdf_data = generate_pdf(
                            content=result["memo"],
                            title="Invention Disclosure Memo",
                            citations=result["citations"],
                        )
                        if pdf_data:
                            st.download_button(
                                label="📄 Download as PDF",
                                data=pdf_data,
                                file_name="invention_memo.pdf",
                                mime="application/pdf",
                                use_container_width=True,
                            )
                    
                    # Show citations from RAG
                    if result["citations"]:
                        with st.expander(f"📖 Patent Citations ({len(result['citations'])})", expanded=True):
                            for citation in result["citations"]:
                                st.markdown(f"**{citation.get('patent_id', 'Unknown')}** (Relevance: {citation.get('relevance', 0):.2f})")
                                st.caption(citation.get('text_snippet', '')[:200])
                                st.divider()
                    
                    # Show metadata
                    with st.expander("ℹ️ Generation Details"):
                        st.write(f"**Model Used:** {result['model']}")
                        st.write(f"**Generation Time:** {result['time_ms']:.0f}ms")
                        st.write(f"**Prior Art Used:** {len(prior_art_chunks)} chunks from {len(retrieved_patents)} patents")
                        st.write(f"**Memo Length:** {len(result['memo'])} characters")
                
                else:
                    st.error(f"❌ Error generating memo: {result['error']}")
                    st.info("💡 **Troubleshooting:**\n- Check if Ollama is running\n- Verify Mistral model is installed: `ollama list`\n- Check API logs for details")


def draft_page():
    """Patent draft generation page with RAG pipeline."""
    st.header("⚖️ Patent Application Draft")
    
    st.markdown("""
    Generate a USPTO-compliant patent application draft using **RAG** (Retrieval-Augmented Generation).
    
    **RAG Pipeline:**  
    📝 Your Description → 🔍 Find Similar Patents → 🤖 Generate USPTO Draft → 📄 Draft with Prior Art Context
    """)
    
    # Two-column layout
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("📥 Input")
        
        # Invention description
        invention_description = st.text_area(
            "Invention Description:",
            placeholder="Provide a comprehensive description of your invention:\n\n- Technical field and problem\n- Detailed solution\n- Key components/steps\n- Advantages over prior art\n- Specific examples\n\nExample: An autonomous delivery drone system featuring multi-sensor obstacle avoidance, AI-powered navigation, secure package delivery...",
            height=250,
            key="draft_invention"
        )
        
        # RAG Options
        with st.expander("🔍 Prior Art Retrieval (RAG)", expanded=True):
            enable_rag_draft = st.checkbox(
                "Enable Prior Art Search",
                value=True,
                help="Automatically search for similar patents to use as context",
                key="draft_rag_enable"
            )
            
            if enable_rag_draft:
                rag_top_k_draft = st.slider(
                    "Number of prior art references:",
                    min_value=1,
                    max_value=10,
                    value=5,
                    help="More references = more context for background section",
                    key="draft_rag_k"
                )
                st.caption("💡 Prior art will be used to write the Background and distinguish your invention.")
        
        # Generation options
        with st.expander("⚙️ Generation Options"):
            mode = st.radio(
                "Generation Mode:",
                options=["Fast & Concise", "Detailed & Comprehensive"],
                index=0,
                help="Fast: ~60-90s, focused draft | Detailed: ~120-180s, full USPTO compliance",
                horizontal=True,
                key="draft_mode"
            )
            
            mode_value = "fast" if mode == "Fast & Concise" else "detailed"
            
            if mode_value == "fast":
                st.info("⚡ **Fast Mode**: Concise draft (~1200-1800 words)")
            else:
                st.info("📚 **Detailed Mode**: Comprehensive draft (~2500-3500 words)")
            
            temperature = st.slider(
                "Creativity (Temperature):",
                min_value=0.0,
                max_value=1.0,
                value=0.7,
                step=0.1,
                key="draft_temp"
            )
            
            if mode_value == "fast":
                max_tokens = st.slider(
                    "Maximum Length:",
                    min_value=1000,
                    max_value=2000,
                    value=1500,
                    step=100,
                    key="draft_tokens_fast"
                )
            else:
                max_tokens = st.slider(
                    "Maximum Length:",
                    min_value=2000,
                    max_value=3500,
                    value=2500,
                    step=250,
                    key="draft_tokens_detailed"
                )
        
        # Generate button
        generate_clicked = st.button(
            "🚀 Generate Patent Draft",
            type="primary",
            use_container_width=True
        )
    
    with col2:
        st.subheader("📤 Generated Draft")
        
        if generate_clicked:
            if not invention_description or len(invention_description) < 50:
                st.warning("⚠️ Please enter a detailed invention description (at least 50 characters).")
            else:
                prior_art_chunks = []
                retrieved_patents = []
                
                # STEP 1: RETRIEVAL (RAG)
                if enable_rag_draft:
                    with st.spinner("🔍 Step 1/2: Retrieving similar patents..."):
                        retrieval_result = retrieve_prior_art(invention_description, top_k=rag_top_k_draft)
                        
                        if retrieval_result["success"] and retrieval_result["chunks"]:
                            prior_art_chunks = format_chunks_for_api(retrieval_result["chunks"])
                            retrieved_patents = retrieval_result["patents"]
                            st.success(f"✅ Found {retrieval_result['num_patents']} relevant patents ({retrieval_result['retrieval_time_ms']:.0f}ms)")
                            
                            with st.expander(f"📚 Retrieved Prior Art ({len(retrieved_patents)} patents)", expanded=False):
                                for patent in retrieved_patents[:5]:
                                    st.markdown(f"**{patent['patent_id']}**: {patent['title']}")
                                    if patent.get('abstract'):
                                        st.caption(patent['abstract'][:200] + "...")
                                    st.divider()
                        else:
                            st.warning("⚠️ No similar patents found. Generating without prior art context.")
                
                # STEP 2: GENERATION (with context)
                wait_time = "60-90 seconds" if mode_value == "fast" else "120-180 seconds"
                step_label = "Step 2/2" if enable_rag_draft else "Generating"
                with st.spinner(f"🤖 {step_label}: Generating USPTO draft... ({wait_time})"):
                    result = generate_draft(
                        invention_description=invention_description,
                        prior_art_chunks=prior_art_chunks,
                        temperature=temperature,
                        max_tokens=max_tokens,
                        mode=mode_value
                    )
                
                if result["success"]:
                    st.success(f"✅ Draft generated in {result['time_seconds']:.1f} seconds!")
                    
                    if prior_art_chunks:
                        st.info(f"🔗 **RAG Context**: Generated using {len(retrieved_patents)} prior art references")
                    
                    st.markdown("---")
                    
                    # Create tabs for sections
                    if result["sections"]:
                        tabs = st.tabs(["Full Draft"] + result["sections"][:5])
                        
                        with tabs[0]:
                            st.markdown(result["draft"])
                        
                        draft_sections = parse_sections_from_draft(result["draft"])
                        for i, section_name in enumerate(result["sections"][:5], 1):
                            with tabs[i]:
                                section_text = draft_sections.get(section_name, "Section not found")
                                st.markdown(f"## {section_name.replace('_', ' ').title()}")
                                st.markdown(section_text)
                    else:
                        st.markdown(result["draft"])
                    
                    # Download buttons
                    col_dl1, col_dl2 = st.columns(2)
                    with col_dl1:
                        st.download_button(
                            label="📥 Download as Text",
                            data=result["draft"],
                            file_name="patent_draft.txt",
                            mime="text/plain",
                            use_container_width=True,
                        )
                    
                    with col_dl2:
                        pdf_data = generate_pdf(
                            content=result["draft"],
                            title="Patent Application Draft",
                            citations=result["citations"],
                        )
                        if pdf_data:
                            st.download_button(
                                label="📄 Download as PDF",
                                data=pdf_data,
                                file_name="patent_draft.pdf",
                                mime="application/pdf",
                                use_container_width=True,
                            )
                    
                    # Show citations from RAG
                    if result["citations"]:
                        with st.expander(f"📖 Prior Art Citations ({len(result['citations'])})", expanded=True):
                            for citation in result["citations"]:
                                st.markdown(f"**{citation.get('patent_id', 'Unknown')}** (Relevance: {citation.get('relevance', 0):.2f})")
                                st.caption(citation.get('text_snippet', '')[:200])
                                st.divider()
                    
                    # Show metadata
                    with st.expander("ℹ️ Generation Details"):
                        st.write(f"**Model Used:** {result['model']}")
                        st.write(f"**Generation Time:** {result['time_ms']:.0f}ms")
                        st.write(f"**Prior Art Used:** {len(prior_art_chunks)} chunks from {len(retrieved_patents)} patents")
                        st.write(f"**Sections Generated:** {len(result['sections'])}")
                        st.write(f"**Draft Length:** {len(result['draft'])} characters")
                
                else:
                    st.error(f"❌ Error generating draft: {result['error']}")
                    st.info("💡 **Troubleshooting:**\n- Check if Ollama is running\n- Verify Mistral model is installed: `ollama list`\n- Check API logs for details")


def search_page():
    """Prior art search page."""
    st.header("🔍 Prior Art Search")
    
    # Initialize session state for search results and selected patent
    if "search_results" not in st.session_state:
        st.session_state.search_results = []
    if "selected_patent" not in st.session_state:
        st.session_state.selected_patent = None
    if "last_query" not in st.session_state:
        st.session_state.last_query = ""
    
    # Show database stats
    try:
        stats_response = requests.get(f"{API_BASE_URL}/stats", timeout=5)
        if stats_response.status_code == 200:
            stats = stats_response.json()
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("📚 Patents in Database", stats.get("patents", 0))
            with col2:
                st.metric("🔍 Searchable Chunks", stats.get("chunks", 0))
            with col3:
                st.metric("📂 Sections Indexed", stats.get("sections", 0))
    except:
        pass
    
    st.markdown("---")
    
    # If a patent is selected, show its details
    if st.session_state.selected_patent:
        if st.button("← Back to Search Results"):
            st.session_state.selected_patent = None
            st.rerun()
        
        view_patent_details(st.session_state.selected_patent)
        return
    
    st.markdown("""
    Search for existing patents using **keyword-based search**. 
    Find relevant prior art for your invention or explore the patent database.
    """)
    
    # Search input
    col1, col2 = st.columns([3, 1])
    
    with col1:
        search_query = st.text_input(
            "🔎 Search query:",
            placeholder="e.g., federated learning privacy, transformer attention, augmented reality...",
        )
    
    with col2:
        top_k = st.number_input("Max results:", min_value=1, max_value=50, value=10)
    
    # Example queries
    st.caption("**Try:** `machine learning edge devices` | `vector database similarity` | `privacy preserving gradient`")
    
    if st.button("🔍 Search Patents", type="primary", use_container_width=True):
        if search_query:
            with st.spinner("🔍 Searching patents..."):
                try:
                    response = requests.post(
                        f"{API_BASE_URL}/search",
                        json={"query": search_query, "top_k": top_k},
                        timeout=30
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        st.session_state.search_results = data.get("results", [])
                        st.session_state.last_query = search_query
                        st.session_state.query_time = data.get("query_time_ms", 0)
                    else:
                        st.error(f"Search failed: {response.text}")
                        st.session_state.search_results = []
                except requests.exceptions.Timeout:
                    st.error("❌ Search timed out. Please try again.")
                except Exception as e:
                    st.error(f"❌ Search error: {str(e)}")
                    st.info("💡 Make sure search indexes are built. Run: `make index-bm25`")
        else:
            st.warning("Please enter a search query.")
    
    # Display search results from session state
    results = st.session_state.search_results
    if results:
        query_time = st.session_state.get("query_time", 0)
        st.success(f"✅ Found **{len(results)} patents** for '{st.session_state.last_query}' in {query_time:.1f}ms")
        
        for i, result in enumerate(results, 1):
            with st.expander(f"**#{i}** {result['patent_id']} — {result['title']}", expanded=(i <= 3)):
                
                # Header row with score
                col_a, col_b = st.columns([3, 1])
                with col_a:
                    st.markdown(f"### {result['title']}")
                with col_b:
                    st.metric("Score", f"{result['score']:.1f}")
                
                # Metadata
                meta_col1, meta_col2, meta_col3 = st.columns(3)
                with meta_col1:
                    st.caption(f"📋 **ID:** {result['patent_id']}")
                with meta_col2:
                    st.caption(f"📁 **Section:** {result.get('section', 'N/A')}")
                with meta_col3:
                    st.caption(f"📅 **Date:** {result.get('publication_date', 'N/A')}")
                
                # Abstract/Technical Field
                st.markdown("**📝 Technical Field / Abstract:**")
                abstract_text = result.get('abstract', '')
                if abstract_text:
                    st.info(abstract_text[:500] + "..." if len(abstract_text) > 500 else abstract_text)
                
                # Matching text
                st.markdown("**🎯 Matching Content:**")
                match_text = result.get('text', '')
                st.code(match_text[:600] + "..." if len(match_text) > 600 else match_text, language="text")
                
                # View full patent button - stores patent_id in session state
                if st.button(f"📖 View Full Patent Details", key=f"view_{i}_{result['patent_id']}"):
                    st.session_state.selected_patent = result['patent_id']
                    st.rerun()
    
    elif st.session_state.last_query:
        st.warning("No results found. Try different search terms.")
        st.info("💡 **Tips:** Use broader keywords, check spelling, or try synonyms")


def view_patent_details(patent_id: str):
    """View full patent details."""
    try:
        response = requests.get(f"{API_BASE_URL}/patents/{patent_id}", timeout=10)
        if response.status_code == 200:
            patent = response.json()
            
            st.markdown("---")
            st.subheader(f"📄 {patent.get('title', patent_id)}")
            st.caption(f"Patent ID: {patent_id}")
            
            # Metadata row
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown(f"**📁 CPC Class:** {patent.get('cpc_class', 'N/A')}")
            with col2:
                st.markdown(f"**📅 Published:** {patent.get('publication_date', 'N/A')}")
            with col3:
                st.markdown(f"**🏢 Assignee:** {patent.get('assignee', 'N/A')}")
            
            st.markdown(f"**👤 Inventor(s):** {patent.get('inventor', 'N/A')}")
            
            st.markdown("---")
            
            # Create tabs for different sections
            tabs = st.tabs(["📋 Technical Field", "📚 Background", "📝 Summary"])
            
            with tabs[0]:
                tech_field = patent.get('technicalfield') or patent.get('abstract', 'Not available')
                st.markdown(tech_field)
            
            with tabs[1]:
                background = patent.get('background', 'Not available')
                st.markdown(background)
            
            with tabs[2]:
                summary = patent.get('summary', 'Not available')
                st.markdown(summary)
            
        else:
            st.error(f"Failed to load patent {patent_id}")
    except Exception as e:
        st.error(f"Error loading patent: {str(e)}")


def about_page():
    """About page with project information."""
    st.header("ℹ️ About Patent Partners Assistant")
    
    st.markdown("""
    ## 🎯 Project Overview
    
    An offline, AI-powered patent assistant that helps lawyers and inventors with:
    - **Prior-Art Search**: BM25 keyword + Vector semantic search
    - **RAG Pipeline**: Automatic prior art retrieval for generation
    - **Invention Memo**: AI-generated analysis comparing to prior art
    - **Patent Drafting**: USPTO-compliant draft with claims
    - **Offline Operation**: Complete privacy with local processing
    
    ## 🏗️ Technical Architecture
    
    ```
    ┌─────────────────────────────────────────────────────────────────┐
    │                      RAG PIPELINE                               │
    │                                                                 │
    │  📝 Invention    🔍 Retrieve       🤖 Generate      📄 Output   │
    │  Description  →  Prior Art     →   with Context  →  + Citations │
    │                  (BM25/Vector)     (Mistral-7B)                 │
    └─────────────────────────────────────────────────────────────────┘
    ```
    
    - **Backend**: FastAPI with SQLite database
    - **Frontend**: Streamlit for lawyer-friendly interface
    - **LLM**: Mistral-7B via Ollama (local inference)
    - **Search**: Hybrid BM25 + Vector (semantic) search
    - **RAG**: Automatic context retrieval for generation
    - **Privacy**: All data stays on local machine
    
    ## 👥 Team
    
    - **Team Lead**: Arya Koirala
    - **Data Engineer**: Devika Amalkar
    - **Backend Engineer**: Nandan P
    - **Frontend Engineer**: Rachel Mathew
    - **DevOps/QA**: Nicholas Joseph
    
    ## 📊 Current Status
    
    ### ✅ Fully Implemented
    - RAG (Retrieval-Augmented Generation) pipeline
    - Prior art search with BM25 indexing
    - LLM integration (Mistral-7B via Ollama)
    - Invention memo generation with citations
    - Patent draft generation (USPTO format)
    - PDF/DOCX export
    - Full Streamlit UI
    
    ### 🔧 Optional Enhancements
    - Vector search (run `make index-vector`)
    - Additional patent data sources
    
    ## 🔗 Links
    
    - **Repository**: [GitHub](https://github.com/nandanpabolu/Capstone-Project-Team-4)
    - **API Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
    - **Issues**: [GitHub Issues](https://github.com/nandanpabolu/Capstone-Project-Team-4/issues)
    
    ## ⚠️ Disclaimer
    
    This tool is for educational and research purposes only. It is not a replacement 
    for professional legal counsel.
    """)


def generate_memo(
    invention_description: str, 
    temperature: float, 
    max_tokens: int, 
    mode: str = "fast",
    prior_art_chunks: List[Dict] = None
) -> Dict[str, Any]:
    """
    Call API to generate invention memo with RAG context.
    
    Args:
        invention_description: Description of the invention
        temperature: Generation temperature
        max_tokens: Maximum tokens to generate
        mode: "fast" or "detailed"
        prior_art_chunks: List of prior art passages for RAG context
    """
    try:
        payload = {
            "invention_description": invention_description,
            "context_chunks": prior_art_chunks if prior_art_chunks else None,
            "include_citations": True,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "mode": mode,
        }
        
        # Adjust timeout based on mode (generous margins over backend timeout)
        timeout = 200 if mode == "fast" else 400
        
        start_time = time.time()
        response = requests.post(
            f"{API_BASE_URL}/generate/memo",
            json=payload,
            timeout=timeout
        )
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            data = response.json()
            return {
                "success": True,
                "memo": data["draft"],
                "citations": data.get("citations", []),
                "time_ms": data.get("generation_time_ms", 0),
                "time_seconds": elapsed,
                "model": data.get("model_used", "unknown"),
            }
        else:
            return {
                "success": False,
                "error": f"API returned status {response.status_code}: {response.text}"
            }
    
    except requests.exceptions.Timeout:
        return {
            "success": False,
            "error": "Request timed out. The model may be processing a very long response."
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


def generate_draft(
    invention_description: str, 
    temperature: float, 
    max_tokens: int, 
    mode: str = "fast",
    prior_art_chunks: List[Dict] = None
) -> Dict[str, Any]:
    """
    Call API to generate patent draft with RAG context.
    
    Args:
        invention_description: Description of the invention
        temperature: Generation temperature
        max_tokens: Maximum tokens to generate
        mode: "fast" or "detailed"
        prior_art_chunks: List of prior art passages for RAG context
    """
    try:
        payload = {
            "invention_description": invention_description,
            "context_chunks": prior_art_chunks if prior_art_chunks else None,
            "include_citations": True,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "mode": mode,
        }
        
        # Adjust timeout based on mode
        timeout = 200 if mode == "fast" else 400
        
        start_time = time.time()
        response = requests.post(
            f"{API_BASE_URL}/generate/draft",
            json=payload,
            timeout=timeout
        )
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            data = response.json()
            return {
                "success": True,
                "draft": data["draft"],
                "sections": data.get("sections", []),
                "citations": data.get("citations", []),
                "time_ms": data.get("generation_time_ms", 0),
                "time_seconds": elapsed,
                "model": data.get("model_used", "unknown"),
            }
        else:
            return {
                "success": False,
                "error": f"API returned status {response.status_code}: {response.text}"
            }
    
    except requests.exceptions.Timeout:
        return {
            "success": False,
            "error": "Request timed out. The model may be processing a very long response."
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


def parse_sections_from_draft(draft_text: str) -> Dict[str, str]:
    """Parse draft text into sections."""
    sections = {}
    current_section = "preamble"
    current_content = []
    
    for line in draft_text.split("\n"):
        if line.strip().startswith("##"):
            # Save previous section
            if current_content:
                sections[current_section] = "\n".join(current_content).strip()
            
            # Start new section
            section_name = line.strip("#").strip().lower().replace(" ", "_")
            current_section = section_name
            current_content = []
        else:
            current_content.append(line)
    
    # Save last section
    if current_content:
        sections[current_section] = "\n".join(current_content).strip()
    
    return sections


def generate_pdf(content: str, title: str, citations: list) -> Optional[bytes]:
    """
    Generate PDF in memory using reportlab.
    
    Args:
        content: Document content
        title: Document title
        citations: List of citations
    
    Returns:
        PDF bytes or None if failed
    """
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
        from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
        from io import BytesIO
        
        # Create in-memory PDF
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72,
        )
        
        elements = []
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'Title',
            parent=styles['Heading1'],
            fontSize=20,
            alignment=TA_CENTER,
            spaceAfter=30,
            textColor='black'
        )
        
        heading_style = ParagraphStyle(
            'Heading',
            parent=styles['Heading2'],
            fontSize=14,
            spaceAfter=12,
            spaceBefore=12,
            textColor='black'
        )
        
        body_style = ParagraphStyle(
            'Body',
            parent=styles['BodyText'],
            fontSize=11,
            alignment=TA_JUSTIFY,
            spaceAfter=12,
        )
        
        # Add title
        elements.append(Paragraph(title, title_style))
        elements.append(Spacer(1, 0.3 * inch))
        
        # Add timestamp
        timestamp = time.strftime("%Y-%m-%d %H:%M")
        timestamp_text = f"<i>Generated: {timestamp}</i>"
        elements.append(Paragraph(timestamp_text, body_style))
        elements.append(Spacer(1, 0.3 * inch))
        
        # Add content
        for line in content.split('\n'):
            line = line.strip()
            if not line:
                elements.append(Spacer(1, 0.1 * inch))
                continue
            
            # Escape HTML
            line = line.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            
            # Format headings
            if line.startswith('##'):
                text = line.strip('#').strip()
                elements.append(Paragraph(f"<b>{text}</b>", heading_style))
            elif line.startswith('-') or line.startswith('*'):
                text = '• ' + line[1:].strip()
                elements.append(Paragraph(text, body_style))
            else:
                elements.append(Paragraph(line, body_style))
        
        # Add citations
        if citations:
            elements.append(PageBreak())
            elements.append(Paragraph("<b>References</b>", heading_style))
            elements.append(Spacer(1, 0.2 * inch))
            
            for i, cite in enumerate(citations, 1):
                cite_text = f"[{i}] {cite.get('patent_id', 'Unknown')}"
                elements.append(Paragraph(cite_text, body_style))
        
        # Build PDF
        doc.build(elements)
        
        # Get PDF bytes
        pdf_bytes = buffer.getvalue()
        buffer.close()
        
        return pdf_bytes
        
    except Exception as e:
        st.error(f"Failed to generate PDF: {e}")
        return None


if __name__ == "__main__":
    main()
