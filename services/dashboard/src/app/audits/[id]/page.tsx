"use client";

import { useState, useEffect } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import DashboardLayout from "@/components/layout/DashboardLayout";
import CrawlProgress from "@/components/audits/CrawlProgress";
import CompetitorAnalysis from "@/components/audits/CompetitorAnalysis";
import ActionItemList from "@/components/actions/ActionItemList";
import { Activity, ShieldAlert, Zap } from "lucide-react";

type AuditDetail = {
  id: string;
  website_id: string;
  status: string;
  health_score: number | null;
  pages_crawled: number;
  pages_total: number;
  tokens_used: number;
  token_budget: number;
  created_at: string;
};

export default function AuditDetailPage() {
  const { id } = useParams();
  const auditId = Array.isArray(id) ? id[0] : id;
  const [audit, setAudit] = useState<AuditDetail | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchAudit = async () => {
      try {
        const res = await api.get(`/audits/${auditId}`);
        setAudit(res.data);
      } catch (err) {
        console.error("Failed to fetch audit details:", err);
      } finally {
        setLoading(false);
      }
    };
    
    // Initial fetch
    fetchAudit();

    // Poll if still active
    const interval = setInterval(() => {
      fetchAudit();
    }, 5000);

    return () => clearInterval(interval);
  }, [auditId]);

  if (loading) return <DashboardLayout><div className="p-8">Loading audit details...</div></DashboardLayout>;
  if (!audit) return <DashboardLayout><div className="p-8 text-red-500">Audit not found.</div></DashboardLayout>;

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Audit Dashboard</h1>
          <p className="text-gray-500 text-sm">Review findings, competitor data, and health scores.</p>
        </div>

        {/* Global Stats */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 flex items-center space-x-4">
            <div className="p-3 bg-indigo-50 text-indigo-600 rounded-lg">
              <Activity className="h-6 w-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-gray-500">Status</p>
              <h3 className="text-lg font-bold text-gray-900 capitalize block">{audit.status}</h3>
            </div>
          </div>
          
          <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 flex items-center space-x-4">
            <div className={`p-3 rounded-lg ${
              audit.health_score === null ? 'bg-gray-50 text-gray-400' :
              audit.health_score > 80 ? 'bg-green-50 text-green-600' :
              audit.health_score > 50 ? 'bg-yellow-50 text-yellow-600' : 'bg-red-50 text-red-600'
            }`}>
              <ShieldAlert className="h-6 w-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-gray-500">Health Score</p>
              <h3 className="text-lg font-bold text-gray-900 block">
                {audit.health_score !== null ? `${audit.health_score}/100` : 'Pending'}
              </h3>
            </div>
          </div>

          <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 flex items-center space-x-4">
            <div className="p-3 bg-blue-50 text-blue-600 rounded-lg">
              <Zap className="h-6 w-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-gray-500">AI Tokens Used</p>
              <h3 className="text-lg font-bold text-gray-900 block">
                {audit.tokens_used.toLocaleString()} <span className="text-xs text-gray-400 font-normal">/ {audit.token_budget.toLocaleString()}</span>
              </h3>
            </div>
          </div>
        </div>

        {/* Real-time Crawl Progress */}
        {(audit.status === "pending" || audit.status === "crawling") && (
          <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
            <CrawlProgress auditId={auditId} />
          </div>
        )}

        {/* Analysis Data (Visible when analyzed or completed) */}
        {(audit.status === "analyzing" || audit.status === "completed") && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 space-y-6">
              <ActionItemList auditId={auditId} />
            </div>
            <div className="space-y-6">
              <CompetitorAnalysis auditId={auditId} />
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
