import json
import logging
from typing import Any, Callable, Dict
import redis

logger = logging.getLogger(__name__)

class StreamConsumer:
    """Base class for consuming Redis Streams via Consumer Groups in Python."""

    def __init__(self, redis_url: str, stream_name: str, group_name: str, consumer_id: str):
        self.redis_client = redis.Redis.from_url(redis_url, decode_responses=False)
        self.stream_name = stream_name
        self.group_name = group_name
        self.consumer_id = consumer_id
        
        self._ensure_group()

    def _ensure_group(self):
        try:
            self.redis_client.xgroup_create(self.stream_name, self.group_name, id="0", mkstream=True)
        except redis.exceptions.ResponseError as e:
            if "BUSYGROUP Consumer Group name already exists" not in str(e):
                logger.warning(f"Failed to create consumer group: {e}")

    def consume(self, handler: Callable[[str, Dict[str, Any]], None], batch_size: int = 10, block_ms: int = 2000):
        """Continuously reads logic from the stream and delegates to handler."""
        while True:
            try:
                # XREADGROUP returns: [[b'stream_name', [(b'message_id', {b'data': b'...'}), ...]]]
                messages = self.redis_client.xreadgroup(
                    groupname=self.group_name,
                    consumername=self.consumer_id,
                    streams={self.stream_name: ">"},
                    count=batch_size,
                    block=block_ms
                )

                if not messages:
                    continue  # Timeout, block again

                for stream, stream_msgs in messages:
                    for msg_id, payload in stream_msgs:
                        try:
                            # Safely extract and parse JSON payload
                            data_bytes = payload.get(b"data") or payload.get("data")
                            data_dict = json.loads(data_bytes)
                            
                            # Invoke domain logic
                            handler(msg_id.decode("utf-8"), data_dict)
                            
                            # Acknowledge on success
                            self.redis_client.xack(self.stream_name, self.group_name, msg_id)
                        except Exception as e:
                            logger.error(f"Error processing message {msg_id}: {e}")
                            # Error routing/DLQ handling would go here

            except Exception as e:
                logger.error(f"Stream consumer fatal error: {e}")
                import time
                time.sleep(1)
