import React, { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowLeft, Banknote, TicketX } from "lucide-react";
import { apiClient } from "@/api/client";
import { Badge, DataState, EmptyState, PageHeader, SubmitError } from "@/components/ui";
import { formatBDT } from "@/lib/money";
import { formatDate, formatDateTime } from "@/lib/dates";
import { PAYMENT_METHODS, type Booking } from "@/types/domain";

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

export const BookingDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const queryClient = useQueryClient();
  const [reason, setReason] = useState("");

  const query = useQuery<Booking>({
    queryKey: ["owner", "booking", id],
    queryFn: () => apiClient<Booking>(`/api/v1/owner/bookings/${id}`),
    enabled: !!id,
  });

  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["owner", "booking", id] });
    void queryClient.invalidateQueries({ queryKey: ["owner", "bookings"] });
    void queryClient.invalidateQueries({ queryKey: ["owner", "payments"] });
    void queryClient.invalidateQueries({ queryKey: ["owner", "overview"] });
  };

  const form = useForm<PaymentValues>({
    resolver: zodResolver(paymentSchema),
    defaultValues: {
      method: "CASH",
      amount: 0,
      transaction_reference: "",
      sender_number: "",
      notes: "",
    },
  });

  const recordPayment = useMutation({
    mutationFn: (values: PaymentValues) =>
      apiClient(`/api/v1/owner/bookings/${id}/payments`, {
        method: "POST",
        body: JSON.stringify({
          method: values.method,
          amount: Number(values.amount),
          transaction_reference: values.transaction_reference?.trim() || null,
          sender_number: values.sender_number?.trim() || null,
          notes: values.notes?.trim() || null,
        }),
      }),
    onSuccess: () => {
      form.reset();
      invalidate();
    },
  });

  const cancel = useMutation({
    mutationFn: () =>
      apiClient<Booking>(`/api/v1/owner/bookings/${id}/cancel`, {
        method: "POST",
        body: JSON.stringify({ reason: reason.trim() || null }),
      }),
    onSuccess: invalidate,
  });

  return (
    <div className="space-y-6">
      <Link to="/owner/bookings" className="inline-flex items-center gap-1 text-xs text-teal-700">
        <ArrowLeft className="w-3.5 h-3.5" /> Back to bookings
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
              subtitle={`${booking.customer_name ?? "Customer"} · ${booking.travellers} traveller(s) · ${formatDateTime(booking.created_at)}`}
              actions={
                <button
                  type="button"
                  onClick={() => cancel.mutate()}
                  disabled={cancel.isPending || ["CANCELLED", "COMPLETED", "EXPIRED"].includes(booking.status)}
                  className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold border border-red-200 text-red-700 rounded-lg disabled:opacity-50"
                >
                  <TicketX className="w-3.5 h-3.5" /> Cancel booking
                </button>
              }
            />

            <div className="flex flex-wrap items-center gap-3">
              <Badge tone={booking.status === "CONFIRMED" ? "teal" : "amber"}>
                {booking.status.replace(/_/g, " ")}
              </Badge>
              <span className="text-xs text-slate-500">
                Hold expires {formatDateTime(booking.hold_expires_at)} · Source {booking.source}
              </span>
              <SubmitError message={cancel.isError ? cancel.error.message : null} />
            </div>

            <section className="bg-white rounded-2xl border border-slate-200 p-6 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 text-sm">
              <div><p className="text-xs text-slate-500">Package</p><p className="font-semibold">{booking.package_title ?? "—"}</p></div>
              <div><p className="text-xs text-slate-500">Departure</p><p className="font-semibold">{formatDate(booking.departure_date ?? null)}</p></div>
              <div><p className="text-xs text-slate-500">Customer phone</p><p className="font-semibold">{booking.customer_phone ?? "—"}</p></div>
              <div><p className="text-xs text-slate-500">Price snapshot / traveller</p><p className="font-semibold">{formatBDT(booking.price_per_traveller)}</p></div>
              <div><p className="text-xs text-slate-500">Discount</p><p className="font-semibold">{formatBDT(booking.discount)}</p></div>
              <div><p className="text-xs text-slate-500">Total (snapshot)</p><p className="text-lg font-bold text-teal-700">{formatBDT(booking.total_amount)}</p></div>
              <div><p className="text-xs text-slate-500">Advance required</p><p className="font-semibold">{formatBDT(booking.advance_required)}</p></div>
              <div><p className="text-xs text-slate-500">Verified amount paid</p><p className="font-semibold">{formatBDT(booking.amount_paid)}</p></div>
              <div><p className="text-xs text-slate-500">Outstanding balance</p><p className="font-semibold">{formatBDT(booking.balance_due)}</p></div>
              {booking.notes && <div className="sm:col-span-3"><p className="text-xs text-slate-500">Notes</p><p className="whitespace-pre-line">{booking.notes}</p></div>}
              {booking.cancellation_reason && (
                <div className="sm:col-span-3">
                  <p className="text-xs text-slate-500">Cancellation reason</p>
                  <p className="whitespace-pre-line">{booking.cancellation_reason}</p>
                </div>
              )}
            </section>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <section className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
                <h3 className="font-bold text-slate-900">Payment ledger</h3>
                {booking.payments.length === 0 ? (
                  <EmptyState title="No payments recorded" message="Verified payments move the booking to CONFIRMED once the advance is covered." />
                ) : (
                  <div className="space-y-2">
                    {booking.payments.map((payment) => (
                      <div key={payment.id} className="border-t border-slate-100 pt-2 text-xs flex items-start justify-between gap-2">
                        <div>
                          <p className="font-semibold text-slate-800">{payment.method.replace(/_/g, " ")} · {formatBDT(payment.amount)}</p>
                          <p className="text-slate-500">{payment.transaction_reference ?? "No reference"} · {formatDateTime(payment.created_at)}</p>
                        </div>
                        <Badge tone={payment.status === "VERIFIED" ? "teal" : payment.status === "REJECTED" ? "red" : "amber"}>
                          {payment.status}
                        </Badge>
                      </div>
                    ))}
                  </div>
                )}
              </section>

              <section className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
                <h3 className="font-bold text-slate-900">Booking events</h3>
                {booking.events.length === 0 ? (
                  <EmptyState title="No events yet" />
                ) : (
                  <ol className="space-y-2 max-h-80 overflow-y-auto">
                    {booking.events.map((event) => (
                      <li key={event.id} className="border-l-2 border-teal-200 pl-3 text-xs">
                        <p className="font-medium text-slate-800">
                          {event.event_type.replace(/_/g, " ")}
                          {event.to_status ? ` → ${event.to_status}` : ""}
                        </p>
                        <p className="text-slate-500">
                          {event.actor_name ?? "System"} · {formatDateTime(event.created_at)}
                        </p>
                        {event.note && <p className="text-slate-600 mt-0.5">{event.note}</p>}
                      </li>
                    ))}
                  </ol>
                )}
              </section>
            </div>

            {!["CANCELLED", "COMPLETED", "EXPIRED"].includes(booking.status) && (
              <form
                noValidate
                onSubmit={form.handleSubmit((values) => recordPayment.mutate(values))}
                className="bg-white rounded-2xl border border-slate-200 p-5 grid grid-cols-1 sm:grid-cols-2 gap-4"
              >
                <div className="sm:col-span-2 flex items-center gap-2">
                  <Banknote className="w-4 h-4 text-teal-600" />
                  <h3 className="font-bold text-slate-900">Record a manual payment (verified immediately)</h3>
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
                  {form.formState.errors.amount && <span className="text-red-600 text-[11px]">{form.formState.errors.amount.message}</span>}
                </label>
                <label className="text-xs font-medium text-slate-700">
                  Transaction reference
                  <input {...form.register("transaction_reference")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
                  {form.formState.errors.transaction_reference && <span className="text-red-600 text-[11px]">{form.formState.errors.transaction_reference.message}</span>}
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
                  Cancellation reason (used when cancelling above)
                  <input value={reason} onChange={(event) => setReason(event.target.value)} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
                </label>
                <div className="sm:col-span-2 flex items-center gap-3">
                  <button
                    type="submit"
                    disabled={recordPayment.isPending}
                    className="px-4 py-2 text-sm font-semibold bg-teal-600 text-white rounded-lg disabled:opacity-60"
                  >
                    {recordPayment.isPending ? "Recording..." : "Record verified payment"}
                  </button>
                  <SubmitError message={recordPayment.isError ? recordPayment.error.message : null} />
                </div>
              </form>
            )}
          </>
        )}
      </DataState>
    </div>
  );
};
