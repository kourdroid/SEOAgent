import logging
from app.tools.llm_client import llm_client

logger = logging.getLogger(__name__)

async def extract_brand_voice(domain_url: str, sample_texts: list[str]) -> str:
    """
    Analyzes existing website content to deduce brand tone, reading level, and vocabulary preferences.
    This profile is passed to the Content Drafter.
    """
    if not sample_texts:
        return "Professional, clear, and concise."
        
    prompt = f"""
    Analyze the following texts from the domain {domain_url} and define their structural Brand Voice profile.
    Output only the profile characteristics (Tone, Formality, Reading Level, Vocabulary style).
    
    Sample Texts:
    {" | ".join([t[:500] for t in sample_texts])}
    """
    
    try:
        voice_profile = await llm_client.generate_completion(prompt=prompt)
        return voice_profile
    except Exception as e:
        logger.error(f"Failed to extract brand voice for {domain_url}: {e}")
        return "Professional and authoritative."
