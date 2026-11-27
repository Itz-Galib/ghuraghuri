import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { BarChart3, Wallet, ReceiptText, Target } from "lucide-react";
import { apiClient } from "@/api/client";
import { DataState, PageHeader } from "@/components/ui";
import { formatBDT } from "@/lib/money";
import { formatDate, formatDateTime } from "@/lib/dates";
import type { Reports } from "@/types/domain";

export const ReportsPage: React.FC = () => {
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  const query = useQuery<Reports>({
    queryKey: ["owner", "reports", dateFrom, dateTo],
    queryFn: () => {
      const params = new URLSearchParams();
      if (dateFrom) params.set("date_from", dateFrom);
      if (dateTo) params.set("date_to", dateTo);
      const suffix = params.toString();
      return apiClient<Reports>(`/api/v1/owner/reports${suffix ? `?${suffix}` : ""}`);
    },
  });

  return (
    <div className="space-y-6">
      <PageHeader title="Business Reports" subtitle="Aggregates use the same definitions as the underlying ledger records." />

      <form className="bg-white rounded-2xl border border-slate-200 p-4 flex flex-col sm:flex-row gap-3" onSubmit={(event) => event.preventDefault()}>
        <label className="text-xs font-medium text-slate-700">
          From
          <input type="date" value={dateFrom} onChange={(event) => setDateFrom(event.target.value)} className="mt-1 block border rounded-lg px-3 py-2 text-sm" />
        </label>
        <label className="text-xs font-medium text-slate-700">
          To
          <input type="date" value={dateTo} onChange={(event) => setDateTo(event.target.value)} className="mt-1 block border rounded-lg px-3 py-2 text-sm" />
        </label>
        <div className="sm:self-end text-xs text-slate-500">Bookings and payments are filtered by creation date.</div>
      </form>

      <DataState
        isLoading={query.isLoading}
        isError={query.isError}
        error={query.error}
        data={query.data}
        onRetry={() => void query.refetch()}
        emptyTitle="No report data"
      >
        {(reports) => (
          <div className="space-y-5">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {[
                { label: "Total bookings", value: String(reports.total_bookings), icon: ReceiptText },
                { label: "Revenue received (verified)", value: formatBDT(reports.revenue_received), icon: Wallet },
                { label: "Outstanding (confirmed)", value: formatBDT(reports.outstanding), icon: BarChart3 },
                { label: "Enquiry → booking conversion", value: `${reports.enquiry_conversion.conversion_rate.toFixed(1)}%`, icon: Target },
              ].map((card) => {
                const Icon = card.icon;
                return (
                  <div key={card.label} className="bg-white rounded-2xl border border-slate-200 p-5 flex items-start gap-3">
                    <span className="p-2 rounded-xl bg-teal-50 text-teal-700"><Icon className="w-5 h-5" /></span>
                    <div>
                      <p className="text-xs text-slate-500">{card.label}</p>
                      <p className="text-lg font-bold text-slate-900 mt-1">{card.value}</p>
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <section className="bg-white rounded-2xl border border-slate-200 p-5">
                <h3 className="font-bold text-slate-900 mb-3">Bookings by status</h3>
                {reports.bookings_by_status.length === 0 ? (
                  <p className="text-xs text-slate-500">No bookings in this range.</p>
                ) : (
                  <table className="w-full text-sm">
                    <thead className="text-left text-xs text-slate-500"><tr><th className="py-2">Status</th><th className="py-2">Count</th><th className="py-2 text-right">Total</th></tr></thead>
                    <tbody>
                      {reports.bookings_by_status.map((row) => (
                        <tr key={row.status} className="border-t border-slate-100">
                          <td className="py-2">{row.status.replace(/_/g, " ")}</td>
                          <td className="py-2">{row.count}</td>
                          <td className="py-2 text-right font-semibold">{formatBDT(row.total_amount)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </section>

              <section className="bg-white rounded-2xl border border-slate-200 p-5">
                <h3 className="font-bold text-slate-900 mb-3">Package popularity (confirmed travellers)</h3>
                {reports.package_popularity.length === 0 ? (
                  <p className="text-xs text-slate-500">No confirmed bookings in this range.</p>
                ) : (
                  <table className="w-full text-sm">
                    <thead className="text-left text-xs text-slate-500"><tr><th className="py-2">Package</th><th className="py-2">Bookings</th><th className="py-2">Travellers</th><th className="py-2 text-right">Revenue</th></tr></thead>
                    <tbody>
                      {reports.package_popularity.map((row) => (
                        <tr key={row.package_id} className="border-t border-slate-100">
                          <td className="py-2">{row.package_title}</td>
                          <td className="py-2">{row.confirmed_bookings}</td>
                          <td className="py-2">{row.confirmed_travellers}</td>
                          <td className="py-2 text-right font-semibold">{formatBDT(row.revenue_received)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </section>
            </div>

            <section className="bg-white rounded-2xl border border-slate-200 p-5">
              <h3 className="font-bold text-slate-900 mb-3">Departure occupancy</h3>
              {reports.departure_occupancy.length === 0 ? (
                <p className="text-xs text-slate-500">No departures in this range.</p>
              ) : (
                <table className="w-full text-sm">
                  <thead className="text-left text-xs text-slate-500">
                    <tr><th className="py-2">Package</th><th className="py-2">Date</th><th className="py-2">Seats</th><th className="py-2">Occupancy</th><th className="py-2">Status</th></tr>
                  </thead>
                  <tbody>
                    {reports.departure_occupancy.map((row) => (
                      <tr key={row.departure_id} className="border-t border-slate-100">
                        <td className="py-2">{row.package_title}</td>
                        <td className="py-2">{formatDate(row.departure_date)}</td>
                        <td className="py-2">{row.seats_booked} / {row.capacity}</td>
                        <td className="py-2">{row.occupancy_percentage.toFixed(1)}%</td>
                        <td className="py-2 text-xs">{row.status}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </section>

            <p className="text-xs text-slate-500">
              {reports.enquiry_conversion.converted_enquiries} of {reports.enquiry_conversion.total_enquiries} enquiries converted ·
              Generated {formatDateTime(reports.generated_at)}
            </p>
          </div>
        )}
      </DataState>
    </div>
  );
};
