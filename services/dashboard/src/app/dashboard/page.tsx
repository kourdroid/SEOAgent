'use client';

import React, { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { MetricsOverview } from '@/components/baseline/MetricsOverview';

export default function DashboardOverviewPage() {
  const [metrics, setMetrics] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // In MVP, we just grab the first website for the current tenant
    // and fetch its baseline metrics.
    const initializeDashboard = async () => {
      try {
        const websites = await api.get('/websites');
        if (websites.length > 0) {
          const site = websites[0];
          const baseline = await api.get(`/gsc/websites/${site.id}/baseline`);
          setMetrics(baseline.baseline_metrics || []);
        } else {
          // If no websites, redirect to onboarding
          window.location.href = '/dashboard/onboarding';
        }
      } catch (err) {
        console.error("Failed to load dashboard metrics", err);
      } finally {
        setLoading(false);
      }
    };

    initializeDashboard();
  }, []);

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-2xl font-bold leading-7 text-gray-900 sm:truncate sm:text-3xl sm:tracking-tight">
          Overview
        </h2>
        <p className="mt-1 text-sm text-gray-500">
          Your current search performance baseline before AI audits.
        </p>
      </div>

      <MetricsOverview metrics={metrics} isLoading={loading} />
    </div>
  );
}
