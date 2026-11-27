import React from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { apiClient } from "@/api/client";
import { Badge, DataState, EmptyState, PageHeader } from "@/components/ui";
import { formatBDT } from "@/lib/money";
import { formatDate, formatDateTime } from "@/lib/dates";
import type { CustomerDetail } from "@/types/domain";

export const CustomerDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const query = useQuery<CustomerDetail>({
    queryKey: ["owner", "customer", id],
    queryFn: () => apiClient<CustomerDetail>(`/api/v1/owner/customers/${id}`),
    enabled: !!id,
  });

  return (
    <div className="space-y-6">
      <Link to="/owner/customers" className="inline-flex items-center gap-1 text-xs text-teal-700">
        <ArrowLeft className="w-3.5 h-3.5" /> Back to customers
      </Link>
      <DataState
        isLoading={query.isLoading}
        isError={query.isError}
        error={query.error}
        data={query.data}
        onRetry={() => void query.refetch()}
        emptyTitle="Customer not found"
      >
        {(customer) => (
          <>
            <PageHeader
              title={customer.full_name}
              subtitle={[customer.phone_normalized, customer.email].filter(Boolean).join(" · ") || "No contact details"}
            />
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              {[
                { label: "Enquiries", value: customer.enquiries_count },
                { label: "Quotations", value: customer.quotations_count },
                { label: "Bookings", value: customer.bookings_count },
                { label: "Profile notes", value: customer.notes ? "Yes" : "No" },
              ].map((item) => (
                <div key={item.label} className="bg-white border border-slate-200 rounded-xl p-4">
                  <p className="text-xs text-slate-500">{item.label}</p>
                  <p className="text-xl font-bold text-slate-900">{item.value}</p>
                </div>
              ))}
            </div>

            {customer.notes && (
              <section className="bg-white border border-slate-200 rounded-2xl p-5">
                <h3 className="font-bold text-slate-900 mb-2">Profile notes</h3>
                <p className="text-sm text-slate-600 whitespace-pre-line">{customer.notes}</p>
              </section>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <section className="bg-white border border-slate-200 rounded-2xl p-5 space-y-3">
                <h3 className="font-bold text-slate-900">Enquiries</h3>
                {customer.enquiries.length === 0 ? (
                  <EmptyState title="No enquiries" />
                ) : (
                  customer.enquiries.map((enquiry) => (
                    <div key={enquiry.id} className="border-t border-slate-100 pt-3 text-sm">
                      <div className="flex items-center justify-between gap-2">
                        <Link
                          to={`/owner/enquiries/${enquiry.id}`}
                          className="font-medium text-teal-700 hover:underline"
                        >
                          {formatDate(enquiry.created_at)} · {enquiry.travellers} traveller(s)
                        </Link>
                        <Badge>{enquiry.status.replace(/_/g, " ")}</Badge>
                      </div>
                      <p className="text-xs text-slate-500 mt-1">{enquiry.notes ?? "No notes"}</p>
                    </div>
                  ))
                )}
              </section>

              <section className="bg-white border border-slate-200 rounded-2xl p-5 space-y-3">
                <h3 className="font-bold text-slate-900">Bookings</h3>
                {customer.bookings.length === 0 ? (
                  <EmptyState title="No bookings" />
                ) : (
                  customer.bookings.map((booking) => (
                    <div key={booking.id} className="border-t border-slate-100 pt-3 text-sm">
                      <div className="flex items-center justify-between gap-2">
                        <Link
                          to={`/owner/bookings/${booking.id}`}
                          className="font-medium text-teal-700 hover:underline"
                        >
                          {booking.booking_number}
                        </Link>
                        <Badge tone={booking.status === "CONFIRMED" ? "teal" : "amber"}>
                          {booking.status.replace(/_/g, " ")}
                        </Badge>
                      </div>
                      <p className="text-xs text-slate-500 mt-1">
                        {formatDate(booking.departure_date ?? null)} · {formatBDT(booking.total_amount)} ·
                        paid {formatBDT(booking.amount_paid)} · {formatDateTime(booking.created_at)}
                      </p>
                    </div>
                  ))
                )}
              </section>
            </div>
          </>
        )}
      </DataState>
    </div>
  );
};
