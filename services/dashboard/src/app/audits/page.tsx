"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";

type Audit = {
  id: string;
  website_id: string;
  status: "pending" | "crawling" | "analyzing" | "completed" | "failed" | "halted_budget";
  health_score: number | null;
  pages_crawled: number;
  pages_total: number;
  tokens_used: number;
  created_at: string;
};

type WebsiteInfo = {
  id: string;
  domain: string;
};

export default function AuditsPage() {
  const [audits, setAudits] = useState<Audit[]>([]);
  const [websites, setWebsites] = useState<WebsiteInfo[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const websitesRes = await api.get("/websites");
      setWebsites(websitesRes.data);
      
      // For MVP, just fetch audits for the first website. 
      // Ideally this would be selected via a dropdown or map over all websites.
      if (websitesRes.data.length > 0) {
        const auditsRes = await api.get(`/audits/website/${websitesRes.data[0].id}`);
        setAudits(auditsRes.data);
      }
    } catch (err) {
      console.error("Failed to fetch audits", err);
    } finally {
      setLoading(false);
    }
  };

  const startNewAudit = async (websiteId: string) => {
    try {
      await api.post("/audits", {
        website_id: websiteId,
        trigger_type: "manual",
        token_budget: 100000,
      });
      fetchData(); // Refresh list immediately
    } catch (err) {
      console.error("Failed to start audit", err);
      alert("Failed to start audit. An audit might already be running.");
    }
  };

  if (loading) return <div className="p-8">Loading audits...</div>;

  return (
    <div className="p-8 max-w-6xl mx-auto space-y-6">
      <div className="flex justify-between items-center">
        <h1 className="text-3xl font-bold text-gray-900">SEO Audits</h1>
        {websites.length > 0 && (
          <button 
            onClick={() => startNewAudit(websites[0].id)}
            className="px-4 py-2 bg-indigo-600 text-white rounded-md hover:bg-indigo-700 transition"
          >
            Run New Audit
          </button>
        )}
      </div>

      {audits.length === 0 ? (
        <div className="bg-white p-6 rounded-lg shadow text-gray-500">
          No audits found. Click "Run New Audit" to begin your first deep crawl.
        </div>
      ) : (
        <div className="bg-white shadow rounded-lg overflow-hidden">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Date</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Status</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Pages</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Health Score</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Actions</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {audits.map((audit) => (
                <tr key={audit.id}>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                    {new Date(audit.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <span className={`px-2 py-1 inline-flex text-xs leading-5 font-semibold rounded-full 
                      ${audit.status === 'completed' ? 'bg-green-100 text-green-800' : ''}
                      ${audit.status === 'crawling' ? 'bg-blue-100 text-blue-800 animate-pulse' : ''}
                      ${audit.status === 'analyzing' ? 'bg-purple-100 text-purple-800 animate-pulse' : ''}
                      ${audit.status === 'pending' ? 'bg-yellow-100 text-yellow-800' : ''}
                      ${audit.status === 'failed' ? 'bg-red-100 text-red-800' : ''}
                    `}>
                      {audit.status.toUpperCase()}
                    </span>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    {audit.pages_crawled} / {audit.pages_total > 0 ? audit.pages_total : '?'}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 font-medium">
                    {audit.health_score ? `${audit.health_score}/100` : '-'}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                    <a href={`/audits/${audit.id}`} className="text-indigo-600 hover:text-indigo-900">View Data &rarr;</a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
