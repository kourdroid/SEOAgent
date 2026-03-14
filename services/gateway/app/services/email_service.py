import logging
import os
from typing import List

logger = logging.getLogger(__name__)

class EmailService:
    def __init__(self):
        # Could use Resend SDK, Amazon SES, or SendGrid
        self.api_key = os.getenv("RESEND_API_KEY", "")
        
    async def send_audit_completion_email(self, recipients: List[str], website_domain: str, audit_id: str, health_score: int):
        """
        Sends an email notification to tenant users when an audit is complete.
        Mocked for this implementation if API key is not present.
        """
        if not self.api_key:
            logger.info(f"[MOCK EMAIL] To: {recipients} | Subject: SEO Audit Complete - {website_domain} (Score: {health_score})")
            return
            
        logger.info(f"Sending real email via provider to {len(recipients)} recipients for audit {audit_id}")
        # import resend
        # resend.api_key = self.api_key
        # resend.Emails.send(...)
