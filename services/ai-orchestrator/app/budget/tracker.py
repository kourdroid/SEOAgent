import logging

logger = logging.getLogger(__name__)

class TokenBudgetTracker:
    def __init__(self, initial_budget: int = 100000, used_tokens: int = 0):
        self.budget = initial_budget
        self.used_tokens = used_tokens
        
    def check_and_deduct(self, tokens: int) -> bool:
        """
        Deducts tokens from budget. Returns True if successful, False if out of budget.
        """
        if self.used_tokens + tokens > self.budget:
            logger.warning(f"Token budget exceeded! Attempted: {tokens}. Used: {self.used_tokens}/{self.budget}")
            return False
            
        self.used_tokens += tokens
        return True
        
    def get_remaining(self) -> int:
        return max(0, self.budget - self.used_tokens)
