from typing import TypedDict, List, Dict, Any, Optional
from langgraph.graph import StateGraph, END
from app.tools.llm_client import llm_client

class DrafterState(TypedDict):
    action_item_id: str
    issue_type: str
    diagnosis: str
    target_keyword: Optional[str]
    current_content: Optional[str]
    brand_voice: str
    drafted_recommendation: Optional[str]
    drafted_alternatives: Optional[Dict[str, Any]]
    validation_errors: List[str]
    retry_count: int

async def draft_content(state: DrafterState) -> DrafterState:
    issue_type = state["issue_type"]
    diagnosis = state["diagnosis"]
    brand_voice = state["brand_voice"]
    
    prompt = f"""
    You are an expert SEO Content Strategist.
    Issue: {issue_type}
    Diagnosis: {diagnosis}
    Brand Voice Guidelines: {brand_voice}
    
    Please draft a concise, high-converting SEO recommendation to solve this issue.
    If it's a content gap, write an outline. If it's a technical issue like a missing title, provide an optimized title.
    Provide the primary recommendation and 2-3 alternatives.
    """
    
    # In full app, we use extract_structured_data. Using mock generation here.
    recommendation = await llm_client.generate_completion(prompt)
    alternatives = {"alt_1": "Alternative option A", "alt_2": "Alternative option B"}
    
    return {
        **state,
        "drafted_recommendation": recommendation,
        "drafted_alternatives": alternatives
    }

async def validate_draft(state: DrafterState) -> DrafterState:
    rec = state["drafted_recommendation"]
    errors = []
    
    if not rec or len(rec) < 10:
        errors.append("Draft is too short or empty.")
        
    return {
        **state,
        "validation_errors": errors
    }

def route_validation(state: DrafterState) -> str:
    if state["validation_errors"] and state["retry_count"] < 2:
        return "draft_content"
    return END

def increment_retry(state: DrafterState) -> DrafterState:
    return {**state, "retry_count": state["retry_count"] + 1}

workflow = StateGraph(DrafterState)

workflow.add_node("draft_content", draft_content)
workflow.add_node("validate_draft", validate_draft)
workflow.add_node("increment_retry", increment_retry)

workflow.set_entry_point("draft_content")
workflow.add_edge("draft_content", "validate_draft")

# Conditional routing from validation
workflow.add_conditional_edges(
    "validate_draft", 
    route_validation,
    {
        "draft_content": "increment_retry",
        END: END
    }
)
workflow.add_edge("increment_retry", "draft_content")

content_drafter_app = workflow.compile()
