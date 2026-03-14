"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";

type CrawlProgressProps = {
  auditId: string;
};

// Polling fallback since we don't have a Websocket proxy configured yet for the MVP
export default function CrawlProgress({ auditId }: CrawlProgressProps) {
  const [crawled, setCrawled] = useState(0);
  const [total, setTotal] = useState(0);
  const [status, setStatus] = useState<string>("pending");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    let interval: NodeJS.Timeout;

    const fetchProgress = async () => {
      try {
        const res = await api.get(`/audits/${auditId}`);
        setCrawled(res.data.pages_crawled);
        setTotal(res.data.pages_total);
        setStatus(res.data.status);
        if (res.data.error_message) setErrorMsg(res.data.error_message);

        if (res.data.status === "completed" || res.data.status === "failed" || res.data.status === "halted_budget") {
          clearInterval(interval);
        }
      } catch (err) {
        console.error("Progress fetch error", err);
      }
    };

    fetchProgress();
    interval = setInterval(fetchProgress, 5000); // Poll every 5s

    return () => clearInterval(interval);
  }, [auditId]);

  if (status === "pending") {
    return <div className="text-sm text-gray-500">Preparing crawler...</div>;
  }

  const percentage = total > 0 ? Math.min(Math.round((crawled / total) * 100), 100) : 0;

  return (
    <div className="w-full max-w-md bg-white p-4 rounded-lg shadow border border-gray-100">
      <div className="flex justify-between items-center mb-2">
        <h3 className="text-sm font-medium text-gray-900">
          {status === 'crawling' ? 'Deep Crawl in Progress' : 'Crawl Completed'}
        </h3>
        <span className="text-sm text-gray-500 font-mono">{crawled} pages</span>
      </div>
      
      <div className="w-full bg-gray-200 rounded-full h-2.5 overflow-hidden">
        <div 
          className={`h-2.5 rounded-full transition-all duration-500 ${status === 'crawling' ? 'bg-blue-600' : 'bg-green-600'}`} 
          style={{ width: `${percentage}%` }}
        />
      </div>
      
      {errorMsg && (
        <div className="mt-3 text-xs text-amber-600 bg-amber-50 p-2 rounded border border-amber-200">
          Note: {errorMsg}
        </div>
      )}
    </div>
  );
}
