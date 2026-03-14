from typing import TypedDict, List, Dict, Any

class GapAnalysisState(TypedDict):
    audit_id: str
    target_keywords: List[str]
    client_pages: List[Dict[str, Any]]
    competitor_snapshots: List[Dict[str, Any]]
    findings: List[Dict[str, Any]]

# Mock implementation since we are not fully using the LLM for gap analysis yet,
# or we'll build the prompt structure in the worker.
# The user story requests gap analysis via vector similarity.

def analyze_gaps(state: GapAnalysisState) -> GapAnalysisState:
    # A full LLM implementation would search Qdrant for each target keyword,
    # compare the top competitor content topics to the client pages,
    # and yield content_gap action items.
    
    findings = state.get("findings", [])
    
    # For MVP: simple deterministic gap flag if we see competitors dominating
    for keyword in state["target_keywords"]:
        # Find if client has page targeting this keyword
        client_focused = any(
            keyword.lower() in str(p.get("title_tag", "")).lower() 
            for p in state["client_pages"]
        )
        
        comps = [c for c in state["competitor_snapshots"] if c["keyword"] == keyword]
        
        if comps and not client_focused:
            findings.append({
                "issue_type": "CONTENT_GAP",
                "severity": 2,
                "url": None, # site-wide issue
                "diagnosis": f"Content gap for core keyword '{keyword}'. Top competitors lack counterplay."
            })
            
    return {"findings": findings, **state}

from langgraph.graph import StateGraph, END

workflow = StateGraph(GapAnalysisState)
workflow.add_node("analyze_gaps", analyze_gaps)
workflow.set_entry_point("analyze_gaps")
workflow.add_edge("analyze_gaps", END)

gap_analysis_app = workflow.compile()
