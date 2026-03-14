"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";

type CompetitorSnapshot = {
  id: string;
  audit_id: string;
  keyword: string;
  serp_rank: number;
  source_url: string;
  qdrant_point_id: string | null;
};

type CompetitorAnalysisProps = {
  auditId: string;
};

export default function CompetitorAnalysis({ auditId }: CompetitorAnalysisProps) {
  const [snapshots, setSnapshots] = useState<CompetitorSnapshot[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchCompetitors = async () => {
      try {
        const res = await api.get(`/competitors/audit/${auditId}`);
        setSnapshots(res.data);
      } catch (err) {
        console.error("Failed to fetch competitors", err);
        setError("Could not load competitor analysis data.");
      } finally {
        setLoading(false);
      }
    };

    fetchCompetitors();
  }, [auditId]);

  if (loading) {
    return <div className="p-4 text-gray-500 animate-pulse">Loading competitor data...</div>;
  }

  if (error) {
    return <div className="p-4 text-red-600 bg-red-50 rounded-md">{error}</div>;
  }

  if (snapshots.length === 0) {
    return (
      <div className="p-6 bg-gray-50 text-center rounded-lg border border-dashed border-gray-300">
        <h3 className="text-gray-700 font-medium">No Competitors Analyzed</h3>
        <p className="text-gray-500 text-sm mt-1">
          Competitor analysis either didn't find results or is still processing in the background.
        </p>
      </div>
    );
  }

  // Group by keyword
  const groupedByKeyword = snapshots.reduce((acc, curr) => {
    if (!acc[curr.keyword]) acc[curr.keyword] = [];
    acc[curr.keyword].push(curr);
    return acc;
  }, {} as Record<string, CompetitorSnapshot[]>);

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-semibold text-gray-900">Competitor SERP Analysis</h2>
      
      {Object.entries(groupedByKeyword).map(([keyword, data]) => (
        <div key={keyword} className="bg-white shadow rounded-lg overflow-hidden border border-gray-100">
          <div className="bg-indigo-50 px-4 py-3 border-b border-indigo-100">
            <h3 className="text-sm font-semibold text-indigo-900">
              Keyword: <span className="text-indigo-600">"{keyword}"</span>
            </h3>
          </div>
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider w-16">Rank</th>
                <th className="px-6 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Source URL</th>
                <th className="px-6 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider w-32">Vector DB</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {data.map((snap) => (
                <tr key={snap.id} className="hover:bg-gray-50">
                  <td className="px-6 py-3 whitespace-nowrap text-sm font-bold text-gray-900">
                    #{snap.serp_rank}
                  </td>
                  <td className="px-6 py-3 whitespace-nowrap text-sm text-gray-600">
                    <a href={snap.source_url} target="_blank" rel="noopener noreferrer" className="text-indigo-600 hover:underline">
                      {snap.source_url.length > 60 ? snap.source_url.substring(0, 60) + "..." : snap.source_url}
                    </a>
                  </td>
                  <td className="px-6 py-3 whitespace-nowrap text-xs text-gray-400 font-mono">
                    {snap.qdrant_point_id ? "✓ Embedded" : "Pending"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}
    </div>
  );
}
