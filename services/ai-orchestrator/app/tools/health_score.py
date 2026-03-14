def calculate_health_score(findings: list[dict], total_pages: int) -> float:
    """
    Calculates a health score from 0-100 based on findings severities and total pages.
    Severity scale:
    1: Critical (-5 pts each)
    2: High (-3 pts each)
    3: Medium (-1 pt each)
    4: Low (-0.2 pts each)
    """
    if total_pages == 0:
        return 0.0

    score = 100.0
    
    # Cap deductions based on number of pages so huge sites aren't instantly 0.
    # We create a penalty pool of max 100 points
    total_penalty = 0.0
    
    for f in findings:
        sev = f.get("severity", 3)
        if sev == 1:
            total_penalty += 5.0
        elif sev == 2:
            total_penalty += 3.0
        elif sev == 3:
            total_penalty += 1.0
        else:
            total_penalty += 0.2
            
    # Normalize penalty by total_pages slightly to avoid immediate failure for big sites
    normalized_penalty = min(total_penalty / max(1, (total_pages / 50.0)), 100.0)
    
    score -= normalized_penalty
    
    return max(0.0, round(score, 1))
