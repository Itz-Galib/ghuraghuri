import React from "react";
import { LayoutDashboard } from "lucide-react";

export const OverviewPage: React.FC = () => {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
          <LayoutDashboard className="w-6 h-6 text-teal-600" />
          Agency Overview
        </h2>
        <p className="text-sm text-slate-500 mt-1">
          Welcome to the GhuraGhuri Travel Desk owner command center.
        </p>
      </div>
      <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-slate-500 text-sm">
        Summary KPI metrics and departure pipeline will populate in Phase 5.
      </div>
    </div>
  );
};
