"use client";

import { AlertTriangle } from "lucide-react";

type CrawlLimitBannerProps = {
  maxPages: number;
  crawledPages: number;
};

export default function CrawlLimitBanner({ maxPages, crawledPages }: CrawlLimitBannerProps) {
  if (crawledPages < maxPages) return null;

  return (
    <div className="bg-amber-50 border-l-4 border-amber-400 p-4 rounded-r-md">
      <div className="flex">
        <div className="flex-shrink-0">
          <AlertTriangle className="h-5 w-5 text-amber-400" aria-hidden="true" />
        </div>
        <div className="ml-3">
          <h3 className="text-sm font-medium text-amber-800">Crawl Limit Reached</h3>
          <div className="mt-2 text-sm text-amber-700">
            <p>
              Your website exceeds the {maxPages}-page limit for your current subscription. 
              The crawler has stopped analyzing new pages to prevent excessive resource usage. 
              Upgrade your plan to unlock full website audits.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
