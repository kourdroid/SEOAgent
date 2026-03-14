import random
from typing import List, Dict, Any

class GSCService:
    """
    Service for interacting with the Google Search Console API.
    """
    
    def __init__(self, refresh_token: str):
        self.refresh_token = refresh_token
        # In a real app, we would initialize the googleapiclient here
        
    def get_baseline_metrics(self, domain: str, keywords: List[str]) -> List[Dict[str, Any]]:
        """
        Fetches the 30-day baseline metrics (impressions, clicks, position) 
        for the given domain and target keywords.
        """
        # Mocking the GSC API response for the MVP milestone
        results = []
        for kw in keywords:
            results.append({
                "keyword": kw,
                "impressions": random.randint(100, 5000),
                "clicks": random.randint(5, 500),
                "ctr": round(random.uniform(1.0, 15.0), 2),
                "position": round(random.uniform(1.0, 50.0), 1)
            })
            
        return results
