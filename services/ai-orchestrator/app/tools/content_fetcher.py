import httpx
import logging
import asyncio
from typing import Optional
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

class ContentFetcher:
    """Fetches and extracts clean text content from external URLs."""
    
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        }

    async def fetch_text(self, url: str) -> Optional[str]:
        """Fetches a URL and extracts the main text content, ignoring nav/footer/ads."""
        try:
            async with httpx.AsyncClient(headers=self.headers, timeout=15.0, follow_redirects=True) as client:
                response = await client.get(url)
                
                if response.status_code == 403:
                    logger.warning(f"Paywall or 403 Forbidden for {url}")
                    return None
                    
                response.raise_for_status()
                return self._extract_clean_text(response.text)
                
        except httpx.RequestError as e:
            logger.error(f"Failed to fetch {url}: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error fetching {url}: {str(e)}")
            return None

    def _extract_clean_text(self, html_content: str) -> str:
        """Uses BeautifulSoup to extract meaningful text from HTML."""
        soup = BeautifulSoup(html_content, "html.parser")
        
        # Remove noisy elements
        for element in soup(["script", "style", "nav", "footer", "header", "noscript", "iframe"]):
            element.decompose()
            
        # Try to find main article content
        main_content = soup.find("main") or soup.find("article") or soup.find("body")
        
        if not main_content:
            return ""
            
        # Get text and collapse whitespace
        text = main_content.get_text(separator=" ")
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        clean_text = " ".join(chunk for chunk in chunks if chunk)
        
        return clean_text
