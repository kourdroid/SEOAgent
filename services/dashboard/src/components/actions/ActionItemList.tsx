"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import { AlertCircle, AlertTriangle, Info, CheckCircle } from "lucide-react";

type ActionItem = {
  id: string;
  audit_id: string;
  url: string | null;
  issue_type: "TECHNICAL" | "CONTENT_GAP" | "CANNIBALIZATION";
  severity: number;
  diagnosis: string;
  approval_status: "PENDING" | "APPROVED" | "REJECTED" | "IMPLEMENTED";
  created_at: string;
};

export default function ActionItemList({ auditId }: { auditId: string }) {
  const [actions, setActions] = useState<ActionItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<string>("ALL");

  useEffect(() => {
    const fetchActions = async () => {
      try {
        const res = await api.get(`/actions/audit/${auditId}`);
        setActions(res.data);
      } catch (err) {
        console.error("Failed to fetch action items:", err);
      } finally {
        setLoading(false);
      }
    };

    fetchActions();
  }, [auditId]);

  if (loading) {
    return <div className="animate-pulse h-32 bg-gray-100 rounded-xl"></div>;
  }

  const filteredActions = filter === "ALL" ? actions : actions.filter(a => a.issue_type === filter);

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-gray-900">Action Items ({actions.length})</h2>
        <div className="flex space-x-2">
          {["ALL", "TECHNICAL", "CONTENT_GAP", "CANNIBALIZATION"].map(f => (
            <button 
              key={f}
              onClick={() => setFilter(f)}
              className={`px-3 py-1 text-xs font-medium rounded-full transition-colors ${
                filter === f 
                  ? "bg-indigo-100 text-indigo-700" 
                  : "bg-gray-50 text-gray-500 hover:bg-gray-100 hover:text-gray-700"
              }`}
            >
              {f.replace("_", " ")}
            </button>
          ))}
        </div>
      </div>
      
      <div className="divide-y divide-gray-100">
        {filteredActions.length === 0 ? (
          <div className="p-8 text-center text-gray-500">
            No action items found for this filter.
          </div>
        ) : (
          filteredActions.map(action => (
            <div key={action.id} className="p-6 hover:bg-gray-50 transition-colors">
              <div className="flex items-start justify-between">
                <div className="flex items-start space-x-3">
                  <SeverityIcon severity={action.severity} />
                  <div>
                    <h4 className="text-sm font-semibold text-gray-900">{action.diagnosis}</h4>
                    {action.url && (
                      <a href={action.url} target="_blank" rel="noopener noreferrer" className="text-xs text-indigo-600 hover:underline mt-1 block">
                        {action.url}
                      </a>
                    )}
                    <div className="mt-2 flex items-center space-x-2">
                      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-100 text-gray-800">
                        {action.issue_type.replace("_", " ")}
                      </span>
                      <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
                        action.approval_status === 'PENDING' ? 'bg-yellow-100 text-yellow-800' :
                        action.approval_status === 'APPROVED' ? 'bg-green-100 text-green-800' :
                        'bg-gray-100 text-gray-800'
                      }`}>
                        {action.approval_status}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

function SeverityIcon({ severity }: { severity: number }) {
  if (severity === 1) return <AlertCircle className="h-5 w-5 text-red-500 mt-0.5 flex-shrink-0" />;
  if (severity === 2) return <AlertTriangle className="h-5 w-5 text-orange-500 mt-0.5 flex-shrink-0" />;
  if (severity === 3) return <Info className="h-5 w-5 text-blue-500 mt-0.5 flex-shrink-0" />;
  return <CheckCircle className="h-5 w-5 text-gray-400 mt-0.5 flex-shrink-0" />;
}
