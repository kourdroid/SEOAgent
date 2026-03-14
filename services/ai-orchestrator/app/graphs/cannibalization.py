from typing import TypedDict, List, Dict, Any

class CannibalizationState(TypedDict):
    audit_id: str
    target_keywords: List[str]
    client_pages: List[Dict[str, Any]]
    findings: List[Dict[str, Any]]

def analyze_cannibalization(state: CannibalizationState) -> CannibalizationState:
    """
    Groups pages by target keyword mapping and detects if multiple pages
    heavily target the same core keyword without clear differentiation.
    """
    findings = state.get("findings", [])
    
    # Very basic rule-based clustering:
    # If title & H1 contain the target keyword perfectly, we assume it's targeting it.
    
    for keyword in state["target_keywords"]:
        competing_pages = []
        for page in state["client_pages"]:
            title = str(page.get("title_tag", "")).lower()
            h_tags = page.get("h_tags", [])
            h1s = [t["text"] for t in h_tags if t["level"] == 1]
            
            # Match condition for cannibalization signal
            kw_lower = keyword.lower()
            if kw_lower in title or any(kw_lower in str(h).lower() for h in h1s):
                competing_pages.append(page.get("url"))
                
        if len(competing_pages) > 1:
            findings.append({
                "issue_type": "CANNIBALIZATION",
                "severity": 2,
                "url": None, # site-wide issue affecting multiple pages
                "diagnosis": f"Keyword cannibalization detected for '{keyword}'. Multiple pages are competing: " + ", ".join(competing_pages)
            })
            
    return {"findings": findings, **state}

from langgraph.graph import StateGraph, END

workflow = StateGraph(CannibalizationState)
workflow.add_node("analyze_cannibalization", analyze_cannibalization)
workflow.set_entry_point("analyze_cannibalization")
workflow.add_edge("analyze_cannibalization", END)

cannibalization_app = workflow.compile()
