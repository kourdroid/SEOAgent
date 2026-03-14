import json
from typing import Any, Dict
import redis
from app.core.config import settings

# Create a global Redis connection pool
redis_pool = redis.ConnectionPool.from_url(settings.REDIS_URL, decode_responses=False)
redis_client = redis.Redis(connection_pool=redis_pool)

class StreamProducer:
    @staticmethod
    def publish(stream_name: str, payload: Dict[str, Any]) -> str:
        """
        Publish a dictionary payload to a specific Redis Stream.
        Serializes the payload to JSON and uses XADD.
        """
        # Redis streams require dict format where keys and values are str/bytes.
        message = {"data": json.dumps(payload)}
        message_id = redis_client.xadd(stream_name, message)
        return message_id.decode("utf-8") if isinstance(message_id, bytes) else str(message_id)

producer = StreamProducer()
