import asyncio
import logging
import json
import psycopg2
from psycopg2.extras import RealDictCursor
from redis.asyncio import Redis

from app.core.config import settings
from app.tools.serp_client import SerpClient
from app.tools.content_fetcher import ContentFetcher
from app.embeddings.embedder import TextEmbedder
from app.embeddings.qdrant_manager import QdrantManager
from app.graphs.technical_audit import technical_audit_app
from app.graphs.gap_analysis import gap_analysis_app
from app.graphs.cannibalization import cannibalization_app
from app.graphs.content_drafter import content_drafter_app
from app.tools.health_score import calculate_health_score
from app.tools.brand_voice import extract_brand_voice
from app.checkpoint.saver import get_checkpoint_saver
import json

logger = logging.getLogger(__name__)

class AnalysisWorker:
    def __init__(self):
        self.redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)
        self.serp_client = SerpClient()
        self.fetcher = ContentFetcher()
        self.embedder = TextEmbedder()
        self.qdrant = QdrantManager()
        self.stream_name = "analysis_jobs"
        self.group_name = "ai_orchestrator"
        
    async def initialize(self):
        try:
            await self.redis.xgroup_create(self.stream_name, self.group_name, id="0", mkstream=True)
        except Exception as e:
            if "BUSYGROUP" not in str(e):
                logger.warning(f"Consumer group error: {str(e)}")

    def _get_db_connection(self):
        """Returns a synchronous psycopg2 connection using the config DATABASE_URL."""
        # Convert dialect for psycopg2 if needed (e.g. postgresql+psycopg2:// to postgresql://)
        db_url = settings.DATABASE_URL.replace("postgresql+psycopg2://", "postgresql://")
        return psycopg2.connect(db_url, cursor_factory=RealDictCursor)

    def _get_target_keywords(self, website_id: str) -> list[str]:
        with self._get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT target_keywords FROM websites WHERE id = %s", (website_id,))
                row = cur.fetchone()
                if row and row['target_keywords']:
                    return row['target_keywords']
        return []

    def _record_snapshot(self, audit_id: str, keyword: str, rank: int, url: str, qdrant_id: str):
        with self._get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO competitor_snapshots (id, created_at, updated_at, audit_id, keyword, serp_rank, source_url, qdrant_point_id)
                    VALUES (gen_random_uuid(), now(), now(), %s, %s, %s, %s, %s)
                    """,
                    (audit_id, keyword, rank, url, qdrant_id)
                )

    def _chunk_text(self, text: str, chunk_size: int = 1500, overlap: int = 200) -> list[str]:
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunks.append(text[start:end])
            start += (chunk_size - overlap)
        return chunks

    async def _process_keyword(self, audit_id: str, keyword: str):
        logger.info(f"Fetching SERP for keyword: {keyword}")
        results = await self.serp_client.fetch_top_10(keyword)
        
        for res in results:
            url = res["url"]
            rank = res["rank"]
            logger.info(f"Fetching content for rank {rank}: {url}")
            
            content = await self.fetcher.fetch_text(url)
            if not content:
                logger.info(f"No content extracted from {url}. Skipping.")
                continue
                
            chunks = self._chunk_text(content)
            embeddings = self.embedder.embed_batch(chunks)
            
            # Store first chunk's point_id in Postgres to link back
            first_qdrant_id = None
            
            for chunk, vec in zip(chunks, embeddings):
                qdrant_id = self.qdrant.insert_competitor_chunk(
                    audit_id=audit_id,
                    keyword=keyword,
                    url=url,
                    rank=rank,
                    text_chunk=chunk,
                    vector=vec
                )
                if not first_qdrant_id and qdrant_id:
                    first_qdrant_id = qdrant_id
                    
            if first_qdrant_id:
                self._record_snapshot(audit_id, keyword, rank, url, first_qdrant_id)
                
    def _get_client_pages(self, audit_id: str) -> list[dict]:
        with self._get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT url, title_tag, meta_description, h_tags, word_count, http_status FROM crawl_pages WHERE audit_id = %s",
                    (audit_id,)
                )
                return cur.fetchall()
                
    def _get_competitor_snapshots(self, audit_id: str) -> list[dict]:
        with self._get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT keyword, serp_rank, source_url FROM competitor_snapshots WHERE audit_id = %s",
                    (audit_id,)
                )
                return cur.fetchall()
                
    def _save_action_items_and_health(self, audit_id: str, findings: list[dict], total_pages: int):
        health_score = calculate_health_score(findings, total_pages)
        
        with self._get_db_connection() as conn:
            with conn.cursor() as cur:
                # Update audit health score
                cur.execute("UPDATE audits SET health_score = %s, status = 'analyzing' WHERE id = %s", (health_score, audit_id))
                
                # Insert action items with LLM recommendations
                for f in findings:
                    alternatives_json = json.dumps(f.get("drafted_alternatives", {})) if f.get("drafted_alternatives") else None
                    cur.execute(
                        """
                        INSERT INTO action_items (id, created_at, updated_at, audit_id, url, issue_type, severity, diagnosis, approval_status, ai_recommendation, ai_alternatives)
                        VALUES (gen_random_uuid(), now(), now(), %s, %s, %s, %s, %s, 'pending', %s, %s)
                        """,
                        (audit_id, f.get("url"), f.get("issue_type"), f.get("severity"), f.get("diagnosis"), f.get("drafted_recommendation"), alternatives_json)
                    )

    async def process_message(self, message_id: str, data: dict):
        audit_id = data.get("audit_id")
        website_id = data.get("website_id")
        status = data.get("status")
        
        if status != "completed":
            logger.info(f"Ignoring audit {audit_id} with status {status}")
            return
            
        logger.info(f"Processing analysis job for audit {audit_id} (website {website_id})")
        
        keywords = self._get_target_keywords(website_id)
        if not keywords:
            logger.warning(f"No target keywords for website {website_id}. Skipping analysis.")
            return
            
        for keyword in keywords:
            await self._process_keyword(audit_id, keyword)
            
        # 2. Run Technical Audit
        client_pages = self._get_client_pages(audit_id)
        all_findings = []
        for page in client_pages:
            state = technical_audit_app.invoke({"page": page, "findings": []})
            all_findings.extend(state["findings"])
            
        # 3. Run Gap Analysis
        comp_snapshots = self._get_competitor_snapshots(audit_id)
        gap_state = gap_analysis_app.invoke({
            "audit_id": audit_id,
            "target_keywords": keywords,
            "client_pages": client_pages,
            "competitor_snapshots": comp_snapshots,
            "findings": []
        })
        all_findings.extend(gap_state["findings"])
        
        # 4. Run Cannibalization Detection
        cann_state = cannibalization_app.invoke({
            "audit_id": audit_id,
            "target_keywords": keywords,
            "client_pages": client_pages,
            "findings": []
        })
        all_findings.extend(cann_state["findings"])
        
        # 4.5 Run Content Drafter for all findings
        if all_findings:
            logger.info("Extracting brand voice for Content Drafter...")
            # We use the raw text from home page or random pages to extract voice
            sample_texts = [p.get("meta_description", "") for p in client_pages[:3]]
            brand_voice = await extract_brand_voice(website_id, sample_texts)
            
            for f in all_findings:
                logger.info(f"Drafting AI recommendation for issue: {f['diagnosis'][:30]}...")
                draft_state = await content_drafter_app.ainvoke({
                    "action_item_id": "drafting",
                    "issue_type": f["issue_type"],
                    "diagnosis": f["diagnosis"],
                    "target_keyword": keywords[0] if keywords else None,
                    "current_content": None,
                    "brand_voice": brand_voice,
                    "retry_count": 0,
                    "validation_errors": []
                })
                # Append the drafted results back into finding
                f["drafted_recommendation"] = draft_state.get("drafted_recommendation")
                f["drafted_alternatives"] = draft_state.get("drafted_alternatives")
        
        # 5. Save results and update health score
        self._save_action_items_and_health(audit_id, all_findings, len(client_pages))
            
        logger.info(f"Full analysis finished for audit {audit_id}. Findings: {len(all_findings)}")

    async def run(self):
        await self.initialize()
        logger.info("Competitor worker listening on analysis_jobs...")
        
        while True:
            try:
                messages = await self.redis.xreadgroup(
                    self.group_name,
                    "worker-1",
                    {self.stream_name: ">"},
                    count=1,
                    block=2000
                )
                
                if not messages:
                    continue
                    
                for stream, msgs in messages:
                    for msg_id, data in msgs:
                        try:
                            await self.process_message(msg_id, data)
                            await self.redis.xack(self.stream_name, self.group_name, msg_id)
                        except Exception as e:
                            logger.error(f"Error processing message {msg_id}: {str(e)}")
                            # A real impl would send to a DLQ after N retries
            except Exception as e:
                logger.error(f"Redis consumer error: {str(e)}")
                await asyncio.sleep(5)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    worker = AnalysisWorker()
    asyncio.run(worker.run())
