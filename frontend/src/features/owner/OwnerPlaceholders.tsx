import React from "react";
import { Package, CalendarDays, TicketCheck, CreditCard, BarChart3 } from "lucide-react";

export const PackagesPage: React.FC = () => (
  <div className="space-y-6">
    <h2 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
      <Package className="w-6 h-6 text-teal-600" /> Tour Packages
    </h2>
    <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-slate-500 text-sm">
      Package CRUD and multi-section editor module will be constructed in Phase 2.
    </div>
  </div>
);

export const DeparturesPage: React.FC = () => (
  <div className="space-y-6">
    <h2 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
      <CalendarDays className="w-6 h-6 text-teal-600" /> Departures & Seats
    </h2>
    <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-slate-500 text-sm">
      Departures schedule and capacity management module will be constructed in Phase 2.
    </div>
  </div>
);

export const BookingsPage: React.FC = () => (
  <div className="space-y-6">
    <h2 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
      <TicketCheck className="w-6 h-6 text-teal-600" /> Bookings
    </h2>
    <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-slate-500 text-sm">
      Atomic booking pipeline and seat holds arriving in Phase 4.
    </div>
  </div>
);

export const PaymentsPage: React.FC = () => (
  <div className="space-y-6">
    <h2 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
      <CreditCard className="w-6 h-6 text-teal-600" /> Payments
    </h2>
    <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-slate-500 text-sm">
      Payment verification ledger and history arriving in Phase 4.
    </div>
  </div>
);

export const ReportsPage: React.FC = () => (
  <div className="space-y-6">
    <h2 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
      <BarChart3 className="w-6 h-6 text-teal-600" /> Business Reports
    </h2>
    <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-slate-500 text-sm">
      Revenue and occupancy aggregate analytics arriving in Phase 5.
    </div>
  </div>
);
