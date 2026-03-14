'use client';

import React, { useState } from 'react';
import { Check, X, Loader2 } from 'lucide-react';
import { api } from '@/lib/api';

interface ApprovalControlsProps {
  actionId: string;
  initialStatus: 'PENDING' | 'APPROVED' | 'REJECTED' | 'IMPLEMENTED';
  userRole?: string; // 'ROLE_OWNER' | 'ROLE_MEMBER' | 'ROLE_VIEWER'
  onStatusChange?: (newStatus: string) => void;
}

export function ApprovalControls({ actionId, initialStatus, userRole, onStatusChange }: ApprovalControlsProps) {
  const [status, setStatus] = useState(initialStatus);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const isViewer = userRole === 'ROLE_VIEWER';

  const handleAction = async (action: 'approve' | 'reject') => {
    try {
      setIsSubmitting(true);
      const res = await api.post(`/actions/${actionId}/${action}`);
      setStatus(res.status);
      if (onStatusChange) {
        onStatusChange(res.status);
      }
    } catch (error) {
      console.error(`Failed to ${action} action item:`, error);
      alert(`Failed to ${action} action item. Please try again.`);
    } finally {
      setIsSubmitting(false);
    }
  };

  if (status === 'APPROVED') {
    return <div className="text-sm font-medium text-emerald-600 flex items-center gap-1"><Check className="w-4 h-4" /> Approved</div>;
  }
  
  if (status === 'REJECTED') {
    return <div className="text-sm font-medium text-red-600 flex items-center gap-1"><X className="w-4 h-4" /> Rejected</div>;
  }

  if (status === 'IMPLEMENTED') {
    return <div className="text-sm font-medium text-blue-600 flex items-center gap-1"><Check className="w-4 h-4" /> Implemented</div>;
  }

  return (
    <div className="flex items-center gap-2">
      <button
        onClick={() => handleAction('approve')}
        disabled={isSubmitting || isViewer}
        className="flex items-center gap-1 px-3 py-1.5 text-sm font-medium text-emerald-700 bg-emerald-50 rounded-md hover:bg-emerald-100 disabled:opacity-50 transition-colors"
        title={isViewer ? "Viewers cannot approve action items" : "Approve this recommendation"}
      >
        {isSubmitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4" />}
        Approve
      </button>
      
      <button
        onClick={() => handleAction('reject')}
        disabled={isSubmitting || isViewer}
        className="flex items-center gap-1 px-3 py-1.5 text-sm font-medium text-red-700 bg-red-50 rounded-md hover:bg-red-100 disabled:opacity-50 transition-colors"
        title={isViewer ? "Viewers cannot reject action items" : "Reject this recommendation"}
      >
        {isSubmitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <X className="w-4 h-4" />}
        Reject
      </button>
    </div>
  );
}
