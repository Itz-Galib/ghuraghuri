import React, { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowLeft, CreditCard, Info, TicketCheck, TicketX } from "lucide-react";
import { apiClient } from "@/api/client";
import { Badge, DataState, EmptyState, PageHeader, SubmitError } from "@/components/ui";
import { formatBDT } from "@/lib/money";
import { formatDate, formatDateTime } from "@/lib/dates";
import {
  BOOKING_STATUSES,
  PAYMENT_METHODS,
  type AgencySettings,
  type Booking,
  type BookingStatus,
} from "@/types/domain";

const PAGE_SIZE = 20;

export const CustomerBookingsPage: React.FC = () => {
  const [status, setStatus] = useState<BookingStatus | "">("");
  const [offset, setOffset] = useState(0);

  const query = useQuery<Booking[]>({
    queryKey: ["customer", "bookings", status, offset],
    queryFn: () => {
      const params = new URLSearchParams({ limit: String(PAGE_SIZE), offset: String(offset) });
      if (status) params.set("status", status);
      return apiClient<Booking[]>(`/api/v1/customer/bookings?${params.toString()}`);
    },
  });

  return (
    <div className="max-w-6xl mx-auto py-10 px-4 sm:px-6 space-y-6">
      <PageHeader title="My Trip Bookings" subtitle="Track reservations, holds and payments for your account." />

      <div className="bg-white rounded-2xl border border-slate-200 p-4 flex flex-wrap items-center gap-3">
        <label className="text-xs text-slate-600 flex items-center gap-2">
          Status
          <select
            aria-label="Filter my bookings by status"
            value={status}
            onChange={(event) => { setStatus(event.target.value as BookingStatus | ""); setOffset(0); }}
            className="border rounded-lg px-3 py-2 text-sm"
          >
            <option value="">All</option>
            {BOOKING_STATUSES.map((item) => <option key={item} value={item}>{item.replace(/_/g, " ")}</option>)}
          </select>
        </label>
        <Link to="/tours" className="ml-auto text-xs font-semibold text-teal-700 hover:underline">
          Explore more tours →
        </Link>
      </div>

      <DataState
        isLoading={query.isLoading}
        isError={query.isError}
        error={query.error}
        data={query.data}
        isEmpty={query.data?.length === 0}
        emptyTitle="No bookings yet"
        emptyMessage="Browse published tours and reserve a departure to see it here."
        onRetry={() => void query.refetch()}
      >
        {(bookings) => (
          <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs text-slate-500">
                <tr>
                  <th className="p-3">Booking</th>
                  <th className="p-3">Package</th>
                  <th className="p-3">Departure</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Total</th>
                  <th className="p-3">Paid</th>
                </tr>
              </thead>
              <tbody>
                {bookings.map((booking) => (
                  <tr key={booking.id} className="border-t border-slate-100 hover:bg-slate-50">
                    <td className="p-3">
                      <Link to={`/account/bookings/${booking.id}`} className="font-semibold text-teal-700 hover:underline">
                        {booking.booking_number}
                      </Link>
                      <p className="text-[11px] text-slate-500">{formatDateTime(booking.created_at)}</p>
                    </td>
                    <td className="p-3">{booking.package_title ?? "—"}</td>
                    <td className="p-3 text-xs">{formatDate(booking.departure_date ?? null)} · {booking.travellers} traveller(s)</td>
                    <td className="p-3"><Badge tone={booking.status === "CONFIRMED" ? "teal" : "amber"}>{booking.status.replace(/_/g, " ")}</Badge></td>
                    <td className="p-3 font-semibold">{formatBDT(booking.total_amount)}</td>
                    <td className="p-3">{formatBDT(booking.amount_paid)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="flex items-center justify-between p-3 border-t border-slate-100 text-xs">
              <button type="button" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))} className="px-3 py-1.5 border rounded-lg disabled:opacity-40">Previous</button>
              <button type="button" disabled={bookings.length < PAGE_SIZE} onClick={() => setOffset(offset + PAGE_SIZE)} className="px-3 py-1.5 border rounded-lg disabled:opacity-40">Next</button>
            </div>
          </div>
        )}
      </DataState>
    </div>
  );
};

const paymentSchema = z
  .object({
    method: z.enum(["BKASH", "NAGAD", "BANK_TRANSFER", "CASH", "OTHER"]),
    amount: z.coerce.number().gt(0, "Amount must be greater than zero"),
    transaction_reference: z.string().optional(),
    sender_number: z.string().optional(),
    notes: z.string().optional(),
  })
  .superRefine((values, ctx) => {
    if (
      ["BKASH", "NAGAD", "BANK_TRANSFER"].includes(values.method) &&
      !values.transaction_reference?.trim()
    ) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["transaction_reference"],
        message: "A transaction reference is required for this method",
      });
    }
  });
type PaymentValues = z.infer<typeof paymentSchema>;

export const CustomerBookingDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const queryClient = useQueryClient();
  const [reason, setReason] = useState("");

  const query = useQuery<Booking>({
    queryKey: ["customer", "booking", id],
    queryFn: () => apiClient<Booking>(`/api/v1/customer/bookings/${id}`),
    enabled: !!id,
  });

  const agencyQuery = useQuery<AgencySettings>({
    queryKey: ["public", "agency"],
    queryFn: () => apiClient<AgencySettings>("/api/v1/public/agency/info"),
  });

  const form = useForm<PaymentValues>({
    resolver: zodResolver(paymentSchema),
    defaultValues: { method: "BKASH", amount: 0, transaction_reference: "", sender_number: "", notes: "" },
  });

  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["customer", "booking", id] });
    void queryClient.invalidateQueries({ queryKey: ["customer", "bookings"] });
  };

  const submitPayment = useMutation({
    mutationFn: (values: PaymentValues) =>
      apiClient(`/api/v1/customer/bookings/${id}/payments`, {
        method: "POST",
        body: JSON.stringify({
          method: values.method,
          amount: Number(values.amount),
          transaction_reference: values.transaction_reference?.trim() || null,
          sender_number: values.sender_number?.trim() || null,
          notes: values.notes?.trim() || null,
        }),
      }),
    onSuccess: () => { form.reset(); invalidate(); },
  });

  const cancel = useMutation({
    mutationFn: () =>
      apiClient<Booking>(`/api/v1/customer/bookings/${id}/cancel`, {
        method: "POST",
        body: JSON.stringify({ reason: reason.trim() || null }),
      }),
    onSuccess: invalidate,
  });

  return (
    <div className="max-w-5xl mx-auto py-10 px-4 sm:px-6 space-y-6">
      <Link to="/account/bookings" className="inline-flex items-center gap-1 text-xs text-teal-700">
        <ArrowLeft className="w-3.5 h-3.5" /> My bookings
      </Link>

      <DataState
        isLoading={query.isLoading}
        isError={query.isError}
        error={query.error}
        data={query.data}
        onRetry={() => void query.refetch()}
        emptyTitle="Booking not found"
      >
        {(booking) => (
          <>
            <PageHeader
              title={booking.booking_number}
              subtitle={`${booking.package_title ?? "Tour"} · ${formatDate(booking.departure_date ?? null)} · ${booking.travellers} traveller(s)`}
              actions={
                <button
                  type="button"
                  onClick={() => cancel.mutate()}
                  disabled={cancel.isPending || ["CANCELLED", "COMPLETED", "EXPIRED"].includes(booking.status)}
                  className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold border border-red-200 text-red-700 rounded-lg disabled:opacity-50"
                >
                  <TicketX className="w-3.5 h-3.5" /> Cancel
                </button>
              }
            />

            <div className="flex flex-wrap items-center gap-3">
              <Badge tone={booking.status === "CONFIRMED" ? "teal" : "amber"}>{booking.status.replace(/_/g, " ")}</Badge>
              <span className="text-xs text-slate-500">
                {booking.status === "PENDING_PAYMENT"
                  ? `Seats held until ${formatDateTime(booking.hold_expires_at)}`
                  : `Booked ${formatDateTime(booking.created_at)}`}
              </span>
              <SubmitError message={cancel.isError ? cancel.error.message : null} />
            </div>

            <section className="bg-white rounded-2xl border border-slate-200 p-6 grid grid-cols-1 sm:grid-cols-3 gap-4 text-sm">
              <div><p className="text-xs text-slate-500">Total</p><p className="text-lg font-bold text-teal-700">{formatBDT(booking.total_amount)}</p></div>
              <div><p className="text-xs text-slate-500">Advance required</p><p className="font-semibold">{formatBDT(booking.advance_required)}</p></div>
              <div><p className="text-xs text-slate-500">Verified paid</p><p className="font-semibold">{formatBDT(booking.amount_paid)}</p></div>
              <div className="sm:col-span-3"><p className="text-xs text-slate-500">Outstanding balance</p><p className="font-semibold">{formatBDT(booking.balance_due)}</p></div>
              {booking.notes && <div className="sm:col-span-3"><p className="text-xs text-slate-500">Your notes</p><p className="whitespace-pre-line">{booking.notes}</p></div>}
              {booking.cancellation_reason && <div className="sm:col-span-3"><p className="text-xs text-slate-500">Cancellation reason</p><p>{booking.cancellation_reason}</p></div>}
            </section>

            <DataState
              isLoading={agencyQuery.isLoading}
              isError={agencyQuery.isError}
              error={agencyQuery.error}
              data={agencyQuery.data}
              emptyTitle="Payment instructions unavailable"
              emptyMessage="Please contact the agency before submitting a payment."
              onRetry={() => void agencyQuery.refetch()}
            >
              {(agency) => (
                <section className="bg-teal-50 border border-teal-100 rounded-2xl p-5 space-y-2 text-sm text-teal-900">
                  <h3 className="font-bold flex items-center gap-2"><Info className="w-4 h-4" /> How to pay {agency.agency_name}</h3>
                  <p className="whitespace-pre-line text-xs">{agency.payment_instructions ?? "No payment instructions have been published yet."}</p>
                  <p className="text-xs">Phone: {agency.phone ?? "Not published"} · Email: {agency.email ?? "Not published"}</p>
                </section>
              )}
            </DataState>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <section className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
                <h3 className="font-bold text-slate-900">Your payment submissions</h3>
                {booking.payments.length === 0 ? (
                  <EmptyState title="No submissions yet" message="Submit a payment on the right after transferring funds." />
                ) : (
                  booking.payments.map((payment) => (
                    <div key={payment.id} className="border-t border-slate-100 pt-2 text-xs">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold">{payment.method.replace(/_/g, " ")} · {formatBDT(payment.amount)}</span>
                        <Badge tone={payment.status === "VERIFIED" ? "teal" : payment.status === "REJECTED" ? "red" : "amber"}>{payment.status}</Badge>
                      </div>
                      <p className="text-slate-500">{payment.transaction_reference ?? "No reference"} · {formatDateTime(payment.created_at)}</p>
                      {payment.rejection_reason && <p className="text-red-700 mt-1">{payment.rejection_reason}</p>}
                    </div>
                  ))
                )}
              </section>

              <section className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
                <h3 className="font-bold text-slate-900">Booking history</h3>
                {booking.events.length === 0 ? (
                  <EmptyState title="No events yet" />
                ) : (
                  <ol className="space-y-2 max-h-72 overflow-y-auto">
                    {booking.events.map((event) => (
                      <li key={event.id} className="border-l-2 border-teal-200 pl-3 text-xs">
                        <p className="font-medium">{event.event_type.replace(/_/g, " ")}{event.to_status ? ` → ${event.to_status}` : ""}</p>
                        <p className="text-slate-500">{event.actor_name ?? "System"} · {formatDateTime(event.created_at)}</p>
                      </li>
                    ))}
                  </ol>
                )}
              </section>
            </div>

            {!["CANCELLED", "COMPLETED", "EXPIRED"].includes(booking.status) && (
              <form
                noValidate
                onSubmit={form.handleSubmit((values) => submitPayment.mutate(values))}
                className="bg-white rounded-2xl border border-slate-200 p-5 grid grid-cols-1 sm:grid-cols-2 gap-4"
              >
                <div className="sm:col-span-2 flex items-center gap-2">
                  <CreditCard className="w-4 h-4 text-teal-600" />
                  <h3 className="font-bold text-slate-900">Submit a payment for verification</h3>
                </div>
                <label className="text-xs font-medium text-slate-700">
                  Method
                  <select {...form.register("method")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm">
                    {PAYMENT_METHODS.map((method) => <option key={method} value={method}>{method.replace(/_/g, " ")}</option>)}
                  </select>
                </label>
                <label className="text-xs font-medium text-slate-700">
                  Amount (BDT)
                  <input type="number" min="0.01" step="0.01" {...form.register("amount", { valueAsNumber: true })} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
                  {form.formState.errors.amount && <span className="block text-red-600 text-[11px]">{form.formState.errors.amount.message}</span>}
                </label>
                <label className="text-xs font-medium text-slate-700">
                  Transaction reference
                  <input {...form.register("transaction_reference")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
                  {form.formState.errors.transaction_reference && <span className="block text-red-600 text-[11px]">{form.formState.errors.transaction_reference.message}</span>}
                </label>
                <label className="text-xs font-medium text-slate-700">
                  Sender number
                  <input {...form.register("sender_number")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
                </label>
                <label className="text-xs font-medium text-slate-700 sm:col-span-2">
                  Notes
                  <input {...form.register("notes")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
                </label>
                <label className="text-xs font-medium text-slate-700 sm:col-span-2">
                  Cancellation reason (if you cancel above)
                  <input value={reason} onChange={(event) => setReason(event.target.value)} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
                </label>
                <div className="sm:col-span-2 flex items-center gap-3">
                  <button
                    type="submit"
                    disabled={submitPayment.isPending}
                    className="px-4 py-2 text-sm font-semibold bg-teal-600 text-white rounded-lg disabled:opacity-60"
                  >
                    {submitPayment.isPending ? "Submitting..." : "Submit payment"}
                  </button>
                  <SubmitError message={submitPayment.isError ? submitPayment.error.message : null} />
                </div>
                <p className="sm:col-span-2 flex items-center gap-1 text-[11px] text-slate-500">
                  <TicketCheck className="w-3 h-3" /> Submissions stay SUBMITTED until the owner verifies them.
                </p>
              </form>
            )}
          </>
        )}
      </DataState>
    </div>
  );
};
