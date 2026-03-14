import base64
import json
import httpx
import asyncio
import logging
from typing import List, Dict, Any
from app.core.config import settings

logger = logging.getLogger(__name__)

class SerpClient:
    """Client for DataForSEO SERP API."""
    
    BASE_URL = "https://api.dataforseo.com/v3/serp/google/organic/live/advanced"
    
    def __init__(self):
        # We need both login and password for Basic Auth, the spec mentions DATAFORSEO_LOGIN.
        # Assuming password might be in the same env var or a separate DATAFORSEO_PASSWORD.
        self.login = settings.DATAFORSEO_LOGIN
        self.password = settings.DATAFORSEO_PASSWORD
        
        credentials = f"{self.login}:{self.password}"
        self.auth_header = f"Basic {base64.b64encode(credentials.encode()).decode()}"

    async def fetch_top_10(self, keyword: str, location_code: int = 2840, language_code: str = "en") -> List[Dict[str, Any]]:
        """
        Fetches the top 10 organic SERP results for a given keyword.
        Implements exponential backoff for rate limits.
        """
        if not self.login or not self.password:
            logger.warning("DataForSEO credentials missing. Returning mock SERP data.")
            return self._mock_data(keyword)

        payload = [{
            "keyword": keyword,
            "location_code": location_code, # Default: US
            "language_code": language_code, # Default: English
            "depth": 10
        }]
        
        headers = {
            "Authorization": self.auth_header,
            "Content-Type": "application/json"
        }

        retries = 3
        backoff = 1

        async with httpx.AsyncClient(timeout=30.0) as client:
            for attempt in range(retries):
                try:
                    response = await client.post(self.BASE_URL, json=payload, headers=headers)
                    if response.status_code == 200:
                        data = response.json()
                        return self._parse_results(data)
                    elif response.status_code == 429:
                        logger.warning(f"Rate limited by DataForSEO. Retrying in {backoff}s...")
                        await asyncio.sleep(backoff)
                        backoff *= 2
                        continue
                    else:
                        logger.error(f"DataForSEO error: {response.status_code} - {response.text}")
                        break
                except httpx.RequestError as e:
                    logger.error(f"Network error calling DataForSEO: {str(e)}")
                    if attempt == retries - 1:
                        break
                    await asyncio.sleep(backoff)
                    backoff *= 2
        
        return []

    def _parse_results(self, raw_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        results = []
        try:
            tasks = raw_data.get("tasks", [])
            if not tasks:
                return results
                
            items = tasks[0].get("result", [])[0].get("items", [])
            for item in items:
                if item.get("type") == "organic":
                    results.append({
                        "rank": item.get("rank_absolute"),
                        "url": item.get("url"),
                        "title": item.get("title"),
                        "description": item.get("description")
                    })
                    if len(results) >= 10:
                        break
        except Exception as e:
            logger.error(f"Failed to parse DataForSEO response: {str(e)}")
            
        return results
        
    def _mock_data(self, keyword: str):
        return [
            {"rank": 1, "url": f"https://example.com/mock-1/{keyword.replace(' ', '-')}", "title": f"Mock 1 for {keyword}", "description": "Mock desc"},
            {"rank": 2, "url": f"https://example.com/mock-2/{keyword.replace(' ', '-')}", "title": f"Mock 2 for {keyword}", "description": "Mock desc"},
            {"rank": 3, "url": f"https://example.com/mock-3/{keyword.replace(' ', '-')}", "title": f"Mock 3 for {keyword}", "description": "Mock desc"},
        ]
