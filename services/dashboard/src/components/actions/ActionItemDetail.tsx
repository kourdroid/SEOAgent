"use client";

import { Check, X, Sparkles, MessageSquare, ExternalLink } from "lucide-react";
import { useState } from "react";

type ActionItemDetails = {
  id: string;
  audit_id: string;
  url: string | null;
  issue_type: string;
  severity: number;
  diagnosis: string;
  approval_status: string;
  ai_recommendation: string | null;
  ai_alternatives: Record<string, string> | null;
};

export default function ActionItemDetail({ item, onUpdate }: { item: ActionItemDetails, onUpdate?: () => void }) {
  const [loading, setLoading] = useState(false);

  const handleApproval = async (status: 'APPROVED' | 'REJECTED') => {
    setLoading(true);
    // Real implementation would call API
    // await api.patch(`/actions/${item.id}/status`, { status });
    setTimeout(() => {
      setLoading(false);
      if (onUpdate) onUpdate();
    }, 500);
  };

  return (
    <div className="bg-white border hover:border-indigo-300 rounded-xl overflow-hidden transition-all shadow-sm group">
      <div className="p-5 border-b border-gray-50 flex justify-between items-start">
        <div className="flex-1 pr-6">
          <div className="flex items-center space-x-2 mb-2">
            <span className={`px-2 py-0.5 rounded text-xs font-bold uppercase ${
              item.severity === 1 ? 'bg-red-100 text-red-800' :
              item.severity === 2 ? 'bg-orange-100 text-orange-800' :
              'bg-blue-100 text-blue-800'
            }`}>
              {item.issue_type.replace("_", " ")}
            </span>
          </div>
          <h3 className="text-gray-900 font-medium">{item.diagnosis}</h3>
          {item.url && (
            <a href={item.url} target="_blank" rel="noopener noreferrer" className="text-sm text-indigo-600 hover:text-indigo-800 mt-2 flex items-center w-fit">
              {item.url} <ExternalLink className="ml-1 h-3 w-3" />
            </a>
          )}
        </div>
      </div>

      {(item.ai_recommendation || item.ai_alternatives) && (
        <div className="bg-indigo-50/50 p-5 border-t border-indigo-100">
          <div className="flex items-center space-x-2 mb-3">
            <Sparkles className="h-4 w-4 text-indigo-500" />
            <span className="text-sm font-semibold text-indigo-900">AI Prescribed Solution</span>
          </div>
          <div className="bg-white p-4 rounded-lg border border-indigo-100 shadow-sm">
            <p className="text-gray-700 text-sm leading-relaxed">{item.ai_recommendation || "No primary recommendation."}</p>
          </div>

          {item.ai_alternatives && Object.keys(item.ai_alternatives).length > 0 && (
            <div className="mt-4">
              <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2 block">Alternatives</span>
              <div className="space-y-2">
                {Object.entries(item.ai_alternatives).map(([key, val]) => (
                  <div key={key} className="text-sm text-gray-600 bg-white px-3 py-2 rounded border border-gray-100 flex gap-2 items-start">
                    <MessageSquare className="h-4 w-4 text-gray-400 mt-0.5 flex-shrink-0" />
                    <span>{val as string}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      <div className="bg-gray-50 px-5 py-3 flex items-center justify-between border-t border-gray-100">
        <span className={`text-xs font-medium px-2 py-1 rounded-md ${
             item.approval_status === 'APPROVED' ? 'bg-green-100 text-green-700' :
             item.approval_status === 'REJECTED' ? 'bg-red-100 text-red-700' :
             'bg-gray-200 text-gray-600'
        }`}>
          {item.approval_status}
        </span>
        
        {item.approval_status === 'PENDING' && (
          <div className="flex space-x-2">
            <button
              onClick={() => handleApproval('REJECTED')}
              disabled={loading}
              className="inline-flex items-center px-3 py-1.5 border border-red-200 text-xs font-medium rounded-md text-red-700 bg-red-50 hover:bg-red-100 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-red-500 disabled:opacity-50"
            >
              <X className="mr-1.5 h-3.5 w-3.5" />
              Reject
            </button>
            <button
              onClick={() => handleApproval('APPROVED')}
              disabled={loading}
              className="inline-flex items-center px-3 py-1.5 border border-transparent text-xs font-medium rounded-md shadow-sm text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 disabled:opacity-50"
            >
              <Check className="mr-1.5 h-3.5 w-3.5" />
              Approve Fix
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
