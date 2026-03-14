'use client';

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';

export default function OnboardingPage() {
  const router = useRouter();
  const [domain, setDomain] = useState('');
  const [keywords, setKeywords] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const keywordList = keywords.split(',').map(k => k.trim()).filter(Boolean);
      await api.post('/websites', {
        domain,
        target_keywords: keywordList,
        max_crawl_pages: 100
      });
      
      // After creating the website, redirect to GSC connection
      window.location.href = 'http://localhost:8000/api/v1/gsc/connect';
    } catch (err: any) {
      setError(err.message || 'Failed to register website');
      setLoading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto py-12 px-4 sm:px-6 lg:px-8">
      <div className="bg-white shadow-sm border border-gray-200 rounded-xl p-8">
        <h2 className="text-2xl font-bold text-gray-900 mb-6">Welcome to SEO Audit AI</h2>
        <p className="text-sm text-gray-600 mb-8">
          Let's get started by adding your primary website and connecting your Google Search Console account.
        </p>

        {error && (
          <div className="bg-red-50 text-red-600 p-4 rounded-md mb-6 text-sm">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <label htmlFor="domain" className="block text-sm font-medium text-gray-700">
              Domain URL
            </label>
            <div className="mt-1">
              <input
                id="domain"
                name="domain"
                type="url"
                required
                placeholder="https://example.com"
                value={domain}
                onChange={(e) => setDomain(e.target.value)}
                className="appearance-none block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm placeholder-gray-400 focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm text-black"
              />
            </div>
          </div>

          <div>
            <label htmlFor="keywords" className="block text-sm font-medium text-gray-700">
              Target Keywords (comma separated)
            </label>
            <div className="mt-1">
              <textarea
                id="keywords"
                name="keywords"
                rows={3}
                placeholder="seo software, site audit tool"
                value={keywords}
                onChange={(e) => setKeywords(e.target.value)}
                className="appearance-none block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm placeholder-gray-400 focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm text-black"
              />
            </div>
          </div>

          <div>
            <button
              type="submit"
              disabled={loading}
              className={`w-full flex justify-center py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white ${
                loading ? 'bg-blue-400 cursor-not-allowed' : 'bg-blue-600 hover:bg-blue-700'
              } focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500`}
            >
              {loading ? 'Processing...' : 'Save & Connect Google Search Console'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
