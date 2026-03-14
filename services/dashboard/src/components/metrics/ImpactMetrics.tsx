'use client';

import React from 'react';
import { TrendingUp, TrendingDown, Minus, Activity } from 'lucide-react';

interface ImpactMetricsProps {
  metrics: {
    baseline_clicks: number;
    baseline_impressions: number;
    current_clicks: number;
    current_impressions: number;
    delta_clicks: number; // Percentage like 15.2
    delta_impressions: number; // Percentage like -5.1
    days_since_approval: number;
  };
}

export function ImpactMetrics({ metrics }: ImpactMetricsProps) {
  const { 
    baseline_clicks, current_clicks, delta_clicks,
    baseline_impressions, current_impressions, delta_impressions,
    days_since_approval
  } = metrics;

  const renderDelta = (delta: number) => {
    if (delta > 0) {
      return (
        <span className="flex items-center text-emerald-600 text-sm font-medium bg-emerald-50 px-2 py-0.5 rounded-full">
          <TrendingUp className="w-3.5 h-3.5 mr-1" />
          +{delta}%
        </span>
      );
    }
    if (delta < 0) {
      return (
        <span className="flex items-center text-red-600 text-sm font-medium bg-red-50 px-2 py-0.5 rounded-full">
          <TrendingDown className="w-3.5 h-3.5 mr-1" />
          {delta}%
        </span>
      );
    }
    return (
      <span className="flex items-center text-gray-500 text-sm font-medium bg-gray-100 px-2 py-0.5 rounded-full">
        <Minus className="w-3.5 h-3.5 mr-1" />
        0%
      </span>
    );
  };

  return (
    <div className="bg-white rounded-xl border border-gray-200 overflow-hidden shadow-sm">
      <div className="px-5 py-4 border-b border-gray-100 flex items-center justify-between bg-gray-50/50">
        <h3 className="font-semibold text-gray-800 flex items-center gap-2">
          <Activity className="w-4 h-4 text-blue-600" />
          30-Day Impact Monitor
        </h3>
        <span className="text-xs font-medium text-gray-500 bg-white px-2 py-1 rounded-md border border-gray-200 shadow-sm">
          {days_since_approval} Days Post-Approval
        </span>
      </div>
      
      <div className="p-5 grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Clicks Metric */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-gray-500 uppercase tracking-wider">Search Clicks</span>
            {renderDelta(delta_clicks)}
          </div>
          <div className="flex items-end gap-3">
            <span className="text-3xl font-bold text-gray-900 flex items-baseline">
              {current_clicks.toLocaleString()}
            </span>
            <span className="text-sm text-gray-400 mb-1 line-through">
              {baseline_clicks.toLocaleString()} baseline
            </span>
          </div>
        </div>

        {/* Impressions Metric */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-gray-500 uppercase tracking-wider">Search Impressions</span>
            {renderDelta(delta_impressions)}
          </div>
          <div className="flex items-end gap-3">
            <span className="text-3xl font-bold text-gray-900 flex items-baseline">
              {current_impressions.toLocaleString()}
            </span>
            <span className="text-sm text-gray-400 mb-1 line-through">
              {baseline_impressions.toLocaleString()} baseline
            </span>
          </div>
        </div>
      </div>
      
      <div className="px-5 py-3 bg-gray-50/50 border-t border-gray-100 text-xs text-gray-500 flex justify-between">
        <span>Impact is calculated comparing {days_since_approval} days prior to implementation with {days_since_approval} days after.</span>
      </div>
    </div>
  );
}
