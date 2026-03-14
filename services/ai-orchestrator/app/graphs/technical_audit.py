from typing import TypedDict, List, Dict, Any

class TechAuditState(TypedDict):
    page: Dict[str, Any]
    findings: List[Dict[str, Any]]

def check_title(state: TechAuditState) -> TechAuditState:
    page = state["page"]
    findings = state["findings"]
    url = page.get("url", "")
    title = page.get("title_tag", "")
    
    if not title:
        findings.append({
            "issue_type": "TECHNICAL",
            "severity": 1,
            "url": url,
            "diagnosis": "Missing title tag."
        })
    elif len(title) < 30:
        findings.append({
            "issue_type": "TECHNICAL",
            "severity": 3,
            "url": url,
            "diagnosis": f"Title tag is too short ({len(title)} characters). Recommended: 40-60 chars."
        })
    elif len(title) > 60:
        findings.append({
            "issue_type": "TECHNICAL",
            "severity": 3,
            "url": url,
            "diagnosis": f"Title tag is too long ({len(title)} characters). Recommended: 40-60 chars."
        })
        
    return {"page": page, "findings": findings}

def check_meta_description(state: TechAuditState) -> TechAuditState:
    page = state["page"]
    findings = state["findings"]
    url = page.get("url", "")
    desc = page.get("meta_description", "")
    
    if not desc:
        findings.append({
            "issue_type": "TECHNICAL",
            "severity": 2,
            "url": url,
            "diagnosis": "Missing meta description."
        })
    elif len(desc) < 70:
        findings.append({
            "issue_type": "TECHNICAL",
            "severity": 4,
            "url": url,
            "diagnosis": f"Meta description is too short ({len(desc)} characters). Recommended: 120-155 chars."
        })
    elif len(desc) > 155:
        findings.append({
            "issue_type": "TECHNICAL",
            "severity": 4,
            "url": url,
            "diagnosis": f"Meta description is too long ({len(desc)} characters). Recommended: 120-155 chars."
        })
        
    return {"page": page, "findings": findings}

def check_h1(state: TechAuditState) -> TechAuditState:
    page = state["page"]
    findings = state["findings"]
    url = page.get("url", "")
    h_tags = page.get("h_tags", [])
    
    h1_count = sum(1 for tag in h_tags if tag.get("level") == 1)
    
    if h1_count == 0:
        findings.append({
            "issue_type": "TECHNICAL",
            "severity": 1,
            "url": url,
            "diagnosis": "Missing H1 tag."
        })
    elif h1_count > 1:
        findings.append({
            "issue_type": "TECHNICAL",
            "severity": 2,
            "url": url,
            "diagnosis": f"Multiple H1 tags found ({h1_count}). Recommended: Exactly one H1 per page."
        })
        
    return {"page": page, "findings": findings}

def check_content(state: TechAuditState) -> TechAuditState:
    page = state["page"]
    findings = state["findings"]
    url = page.get("url", "")
    word_count = page.get("word_count", 0)
    
    if word_count < 300:
        findings.append({
            "issue_type": "TECHNICAL",
            "severity": 2,
            "url": url,
            "diagnosis": f"Thin content detected ({word_count} words). Recommended: Minimum 300 words for indexable pages."
        })
        
    return {"page": page, "findings": findings}

def check_status(state: TechAuditState) -> TechAuditState:
    page = state["page"]
    findings = state["findings"]
    url = page.get("url", "")
    status = page.get("http_status")
    
    if status and status >= 400:
        findings.append({
            "issue_type": "TECHNICAL",
            "severity": 1,
            "url": url,
            "diagnosis": f"Page returned HTTP {status} error."
        })
        
    return {"page": page, "findings": findings}

from langgraph.graph import StateGraph, END

# Initialize the graph
workflow = StateGraph(TechAuditState)

# Add nodes
workflow.add_node("check_title", check_title)
workflow.add_node("check_meta", check_meta_description)
workflow.add_node("check_h1", check_h1)
workflow.add_node("check_content", check_content)
workflow.add_node("check_status", check_status)

# Set edges
workflow.set_entry_point("check_title")
workflow.add_edge("check_title", "check_meta")
workflow.add_edge("check_meta", "check_h1")
workflow.add_edge("check_h1", "check_content")
workflow.add_edge("check_content", "check_status")
workflow.add_edge("check_status", END)

technical_audit_app = workflow.compile()
