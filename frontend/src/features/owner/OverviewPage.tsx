import React from "react";
import { useQuery } from "@tanstack/react-query";
import {
  LayoutDashboard,
  Inbox,
  CalendarClock,
  TicketCheck,
  CreditCard,
  Users,
  Wallet,
} from "lucide-react";
import { apiClient } from "@/api/client";
import { PageHeader, DataState, EmptyState } from "@/components/ui";
import { formatBDT } from "@/lib/money";
import type { Overview } from "@/types/domain";

export const OverviewPage: React.FC = () => {
  const query = useQuery<Overview>({
    queryKey: ["owner", "overview"],
    queryFn: () => apiClient<Overview>("/api/v1/owner/dashboard/overview"),
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="Agency Overview"
        subtitle="Live figures calculated from this agency's records."
      />
      <DataState
        isLoading={query.isLoading}
        isError={query.isError}
        error={query.error}
        data={query.data}
        onRetry={() => void query.refetch()}
        emptyTitle="No activity yet"
        emptyMessage="Once enquiries, bookings and payments are recorded, the numbers appear here."
      >
        {(overview) => {
          const allEmpty =
            overview.total_bookings === 0 &&
            overview.total_customers === 0 &&
            overview.new_enquiries === 0;
          const cards = [
            { label: "New enquiries", value: String(overview.new_enquiries), icon: Inbox },
            { label: "Follow-ups due", value: String(overview.follow_ups_due), icon: CalendarClock },
            { label: "Pending bookings", value: String(overview.pending_bookings), icon: TicketCheck },
            { label: "Upcoming departures", value: String(overview.upcoming_departures), icon: CalendarClock },
            {
              label: "Payments awaiting verification",
              value: String(overview.payments_awaiting_verification),
              icon: CreditCard,
            },
            {
              label: "Awaiting verification amount",
              value: formatBDT(overview.payments_awaiting_amount),
              icon: CreditCard,
            },
            { label: "Total customers", value: String(overview.total_customers), icon: Users },
            { label: "Total bookings", value: String(overview.total_bookings), icon: TicketCheck },
            { label: "Revenue received", value: formatBDT(overview.revenue_received), icon: Wallet },
          ];
          return (
            <div className="space-y-6">
              {allEmpty && (
                <EmptyState
                  title="No activity yet"
                  message="Publish a tour and receive an enquiry to start the pipeline."
                />
              )}
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                {cards.map((card) => {
                  const Icon = card.icon;
                  return (
                    <div
                      key={card.label}
                      className="bg-white rounded-2xl border border-slate-200 p-5 flex items-start gap-4"
                    >
                      <span className="p-2 rounded-xl bg-teal-50 text-teal-700">
                        <Icon className="w-5 h-5" />
                      </span>
                      <div>
                        <p className="text-xs text-slate-500">{card.label}</p>
                        <p className="text-xl font-bold text-slate-900 mt-1">{card.value}</p>
                      </div>
                    </div>
                  );
                })}
              </div>
              <p className="flex items-center gap-2 text-xs text-slate-500">
                <LayoutDashboard className="w-3.5 h-3.5" />
                Revenue received counts verified payments only.
              </p>
            </div>
          );
        }}
      </DataState>
    </div>
  );
};
