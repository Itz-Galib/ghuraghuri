import React from "react";
import { TicketCheck } from "lucide-react";

export const CustomerBookingsPage: React.FC = () => {
  return (
    <div className="max-w-4xl mx-auto py-10 px-4 sm:px-6">
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-8 text-center">
        <TicketCheck className="w-12 h-12 text-teal-600 mx-auto mb-3" />
        <h2 className="text-xl font-bold text-slate-900 mb-2">My Trip Bookings</h2>
        <p className="text-sm text-slate-500 max-w-sm mx-auto">
          You currently have no active tour reservations. Explore available tour packages to book your next trip.
        </p>
      </div>
    </div>
  );
};
