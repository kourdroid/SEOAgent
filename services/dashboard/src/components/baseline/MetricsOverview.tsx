import React from 'react';

interface MetricResult {
  keyword: string;
  impressions: number;
  clicks: number;
  ctr: number;
  position: number;
}

interface MetricsOverviewProps {
  metrics: MetricResult[];
  isLoading: boolean;
}

export function MetricsOverview({ metrics, isLoading }: MetricsOverviewProps) {
  if (isLoading) {
    return (
      <div className="animate-pulse space-y-4">
        <div className="h-8 bg-gray-200 rounded w-1/4"></div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map(i => (
            <div key={i} className="h-24 bg-gray-200 rounded"></div>
          ))}
        </div>
      </div>
    );
  }

  if (!metrics || metrics.length === 0) {
    return (
      <div className="bg-white p-6 rounded-lg border border-gray-200 flex items-center justify-center text-gray-500">
        No baseline metrics available.
      </div>
    );
  }

  // Aggregate totals
  const totalImpressions = metrics.reduce((acc, curr) => acc + curr.impressions, 0);
  const totalClicks = metrics.reduce((acc, curr) => acc + curr.clicks, 0);
  const avgCtr = (metrics.reduce((acc, curr) => acc + curr.ctr, 0) / metrics.length).toFixed(2);
  const avgPosition = (metrics.reduce((acc, curr) => acc + curr.position, 0) / metrics.length).toFixed(1);

  return (
    <div className="space-y-6">
      <h3 className="text-lg font-medium text-gray-900">30-Day Baseline Metrics</h3>
      
      {/* KPI Cards */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-4">
        <div className="bg-white overflow-hidden shadow-sm rounded-lg border border-gray-100">
          <div className="px-4 py-5 sm:p-6">
            <dt className="text-sm font-medium text-gray-500 truncate">Total Impressions</dt>
            <dd className="mt-1 text-3xl font-semibold text-gray-900">{totalImpressions.toLocaleString()}</dd>
          </div>
        </div>
        <div className="bg-white overflow-hidden shadow-sm rounded-lg border border-gray-100">
          <div className="px-4 py-5 sm:p-6">
            <dt className="text-sm font-medium text-gray-500 truncate">Total Clicks</dt>
            <dd className="mt-1 text-3xl font-semibold text-gray-900">{totalClicks.toLocaleString()}</dd>
          </div>
        </div>
        <div className="bg-white overflow-hidden shadow-sm rounded-lg border border-gray-100">
          <div className="px-4 py-5 sm:p-6">
            <dt className="text-sm font-medium text-gray-500 truncate">Average CTR</dt>
            <dd className="mt-1 text-3xl font-semibold text-gray-900">{avgCtr}%</dd>
          </div>
        </div>
        <div className="bg-white overflow-hidden shadow-sm rounded-lg border border-gray-100">
          <div className="px-4 py-5 sm:p-6">
            <dt className="text-sm font-medium text-gray-500 truncate">Average Position</dt>
            <dd className="mt-1 text-3xl font-semibold text-gray-900">{avgPosition}</dd>
          </div>
        </div>
      </div>

      {/* Keywords Table */}
      <div className="bg-white shadow-sm rounded-lg border border-gray-100 overflow-hidden">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Keyword</th>
              <th scope="col" className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Impressions</th>
              <th scope="col" className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Clicks</th>
              <th scope="col" className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">CTR</th>
              <th scope="col" className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Position</th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {metrics.map((row, idx) => (
              <tr key={idx} className="hover:bg-gray-50">
                <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">{row.keyword}</td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 text-right">{row.impressions.toLocaleString()}</td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 text-right">{row.clicks.toLocaleString()}</td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 text-right">{row.ctr}%</td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 text-right">{row.position}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
