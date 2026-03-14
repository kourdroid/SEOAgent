'use client';

import React, { useState, useEffect } from 'react';
import { useParams } from 'next/navigation';
import { Download, FileText, Loader2, AlertCircle, CheckCircle } from 'lucide-react';
import { api } from '@/lib/api';

export default function ReportPage() {
  const params = useParams();
  const auditId = params.id as string;

  const [reportId, setReportId] = useState<string | null>(null);
  const [status, setStatus] = useState<'IDLE' | 'REQUESTED' | 'GENERATING' | 'COMPLETED' | 'FAILED'>('IDLE');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let interval: NodeJS.Timeout;

    if ((status === 'REQUESTED' || status === 'GENERATING') && reportId) {
      interval = setInterval(async () => {
        try {
          const res = await api.get(`/reports/${reportId}`);
          setStatus(res.status);
          
          if (res.status === 'COMPLETED' || res.status === 'FAILED') {
            clearInterval(interval);
          }
        } catch (err) {
          console.error("Failed to check report status", err);
        }
      }, 3000);
    }

    return () => {
      if (interval) clearInterval(interval);
    };
  }, [status, reportId]);

  const requestReport = async () => {
    try {
      setError(null);
      setStatus('REQUESTED');
      const res = await api.post(`/audits/${auditId}/report`);
      setReportId(res.report_id);
    } catch (err: any) {
      setStatus('FAILED');
      setError(err.message || 'Failed to request report generation');
    }
  };

  const downloadReport = async () => {
    if (!reportId || status !== 'COMPLETED') return;
    
    // Create an invisible iframe/link to trigger the browser download
    const link = document.createElement('a');
    // Using the api URL base directly for the download route
    link.href = `http://localhost:8000/api/v1/reports/${reportId}/download`;
    link.target = '_blank';
    link.download = `SEO_Audit_Report_${auditId}.pdf`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="max-w-4xl mx-auto p-6 space-y-8 h-full min-h-[500px] flex flex-col justify-center">
      <div className="bg-white p-10 rounded-2xl shadow-sm border border-gray-200 text-center space-y-6">
        <div className="flex justify-center">
          <div className="p-4 bg-blue-50 rounded-full text-blue-600">
            <FileText className="w-12 h-12" />
          </div>
        </div>
        
        <div className="space-y-2">
          <h1 className="text-2xl font-bold text-gray-900">Executive SEO Report</h1>
          <p className="text-gray-500 max-w-lg mx-auto">
            Generate a comprehensive PDF report containing all audit findings, AI recommendations, approval statuses, and impact metrics.
          </p>
        </div>

        {error && (
          <div className="p-4 bg-red-50 text-red-700 rounded-lg flex items-center justify-center gap-2 text-sm font-medium">
            <AlertCircle className="w-5 h-5" />
            {error}
          </div>
        )}

        <div className="pt-4 flex justify-center">
          {status === 'IDLE' && (
            <button
              onClick={requestReport}
              className="px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg transition-colors flex items-center gap-2 shadow-sm"
            >
              <FileText className="w-5 h-5" />
              Generate PDF Report
            </button>
          )}

          {(status === 'REQUESTED' || status === 'GENERATING') && (
            <div className="flex flex-col items-center gap-3">
              <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
              <p className="text-sm font-medium text-gray-600">
                {status === 'REQUESTED' ? 'Queued for generation...' : 'Rendering PDF...'}
              </p>
            </div>
          )}

          {status === 'COMPLETED' && (
            <div className="flex flex-col items-center gap-4">
              <div className="flex items-center gap-2 text-emerald-600 font-medium">
                <CheckCircle className="w-5 h-5" />
                Report is ready
              </div>
              <button
                onClick={downloadReport}
                className="px-6 py-3 bg-emerald-600 hover:bg-emerald-700 text-white font-medium rounded-lg transition-colors flex items-center gap-2 shadow-sm"
              >
                <Download className="w-5 h-5" />
                Download PDF
              </button>
            </div>
          )}

          {status === 'FAILED' && !error && (
             <div className="p-4 bg-red-50 text-red-700 rounded-lg flex items-center justify-center gap-2 text-sm font-medium mt-4">
             <AlertCircle className="w-5 h-5" />
             Report generation failed. Please try again.
           </div>
          )}
        </div>
      </div>
    </div>
  );
}
