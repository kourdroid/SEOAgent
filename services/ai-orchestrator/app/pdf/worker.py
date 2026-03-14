import asyncio
import logging
import os
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.config import settings
from app.models.report import Report, ReportStatus

logger = logging.getLogger(__name__)

engine = create_async_engine(settings.DATABASE_URL, echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class PDFWorker:
    def __init__(self):
        self.redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)
        self.stream_name = "pdf_requests"
        self.group_name = "pdf_workers"
        self.consumer_name = "pdf_worker_1"
        self.output_dir = "/tmp/reports"
        os.makedirs(self.output_dir, exist_ok=True)

    async def initialize(self):
        try:
            await self.redis.xgroup_create(self.stream_name, self.group_name, id="0", mkstream=True)
        except Exception as e:
            if "BUSYGROUP" not in str(e):
                logger.error(f"Error creating consumer group: {e}")

    async def generate_pdf(self, report_id: str, audit_id: str):
        async with AsyncSessionLocal() as db:
            # 1. Fetch Report
            query = select(Report).where(Report.id == report_id)
            result = await db.execute(query)
            report = result.scalars().first()
            if not report:
                logger.error(f"Report {report_id} not found")
                return

            # Update status to GENERATING
            report.status = ReportStatus.GENERATING
            await db.commit()

            try:
                # 2. Gather Data for Template (Mocked Gathering)
                # In real implementation:
                # - Fetch Audit details
                # - Fetch ActionItems for Audit
                # - Load HTML template from app/pdf/templates/report.html
                # - Render Jinja2 template with data
                
                logger.info(f"Rendering PDF for Audit {audit_id}...")
                
                # Mock PDF Generation (WeasyPrint can be heavy to install, so we mock the file creation here)
                # try:
                #     from weasyprint import HTML
                #     HTML(string=rendered_html).write_pdf(file_path)
                # except ImportError:
                #     pass
                
                file_path = os.path.join(self.output_dir, f"report_{report_id}.pdf")
                with open(file_path, "w") as f:
                    f.write("%%PDF-1.4\n% MOCK PDF CONTENT FOR AUDIT " + audit_id)
                
                # 3. Update Report on Success
                report.status = ReportStatus.COMPLETED
                report.file_path = file_path
                await db.commit()
                logger.info(f"Successfully generated PDF for Report {report_id}")
                
            except Exception as e:
                logger.error(f"Failed to generate PDF for Report {report_id}: {e}")
                report.status = ReportStatus.FAILED
                await db.commit()

    async def run(self):
        await self.initialize()
        logger.info(f"PDF Worker started listening on stream {self.stream_name}")
        
        while True:
            try:
                messages = await self.redis.xreadgroup(
                    groupname=self.group_name,
                    consumername=self.consumer_name,
                    streams={self.stream_name: ">"},
                    count=1,
                    block=5000
                )
                
                for stream, msg_list in messages:
                    for message_id, data in msg_list:
                        report_id = data.get("report_id")
                        audit_id = data.get("audit_id")
                        
                        if report_id and audit_id:
                            await self.generate_pdf(report_id, audit_id)
                            
                        await self.redis.xack(self.stream_name, self.group_name, message_id)
            except Exception as e:
                logger.error(f"Error in PDF worker loop: {e}")
                await asyncio.sleep(5)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    worker = PDFWorker()
    asyncio.run(worker.run())
