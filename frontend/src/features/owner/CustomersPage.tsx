import React from "react";
import { Users } from "lucide-react";

export const CustomersPage: React.FC = () => (
  <div className="space-y-6">
    <h2 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
      <Users className="w-6 h-6 text-teal-600" /> Customers
    </h2>
    <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-slate-500 text-sm">
      Customer directory and history arriving in Phase 3.
    </div>
  </div>
);
