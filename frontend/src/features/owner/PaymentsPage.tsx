import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Search, XCircle } from "lucide-react";
import { apiClient } from "@/api/client";
import { Badge, DataState, PageHeader, SubmitError } from "@/components/ui";
import { formatBDT } from "@/lib/money";
import { formatDateTime } from "@/lib/dates";
import {
  PAYMENT_METHODS,
  PAYMENT_STATUSES,
  type Payment,
  type PaymentMethod,
  type PaymentStatus,
} from "@/types/domain";

const PAGE_SIZE = 20;

export const PaymentsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [status, setStatus] = useState<PaymentStatus | "">("");
  const [method, setMethod] = useState<PaymentMethod | "">("");
  const [offset, setOffset] = useState(0);
  const [rejectingId, setRejectingId] = useState<string | null>(null);
  const [rejectReason, setRejectReason] = useState("");

  const query = useQuery<Payment[]>({
    queryKey: ["owner", "payments", status, method, offset],
    queryFn: () => {
      const params = new URLSearchParams({ limit: String(PAGE_SIZE), offset: String(offset) });
      if (status) params.set("status", status);
      if (method) params.set("method", method);
      return apiClient<Payment[]>(`/api/v1/owner/payments?${params.toString()}`);
    },
  });

  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["owner", "payments"] });
    void queryClient.invalidateQueries({ queryKey: ["owner", "bookings"] });
    void queryClient.invalidateQueries({ queryKey: ["owner", "overview"] });
  };

  const verify = useMutation({
    mutationFn: (paymentId: string) =>
      apiClient<Payment>(`/api/v1/owner/payments/${paymentId}/verify`, { method: "POST" }),
    onSuccess: invalidate,
  });

  const reject = useMutation({
    mutationFn: (paymentId: string) =>
      apiClient<Payment>(`/api/v1/owner/payments/${paymentId}/reject`, {
        method: "POST",
        body: JSON.stringify({ reason: rejectReason.trim() }),
      }),
    onSuccess: () => {
      setRejectingId(null);
      setRejectReason("");
      invalidate();
    },
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="Payments"
        subtitle="Append-only ledger. Customer submissions become effective only after verification."
      />

      <div className="bg-white rounded-2xl border border-slate-200 p-4 flex flex-col sm:flex-row gap-3">
        <label className="flex items-center gap-2 text-xs text-slate-600 flex-1">
          <Search className="w-4 h-4 text-slate-400" />
          Status
          <select
            aria-label="Filter payments by status"
            value={status}
            onChange={(event) => { setStatus(event.target.value as PaymentStatus | ""); setOffset(0); }}
            className="border rounded-lg px-2 py-1.5 text-sm"
          >
            <option value="">All</option>
            {PAYMENT_STATUSES.map((item) => <option key={item} value={item}>{item}</option>)}
          </select>
        </label>
        <label className="flex items-center gap-2 text-xs text-slate-600">
          Method
          <select
            aria-label="Filter payments by method"
            value={method}
            onChange={(event) => { setMethod(event.target.value as PaymentMethod | ""); setOffset(0); }}
            className="border rounded-lg px-2 py-1.5 text-sm"
          >
            <option value="">All</option>
            {PAYMENT_METHODS.map((item) => <option key={item} value={item}>{item.replace(/_/g, " ")}</option>)}
          </select>
        </label>
      </div>

      <DataState
        isLoading={query.isLoading}
        isError={query.isError}
        error={query.error}
        data={query.data}
        isEmpty={query.data?.length === 0}
        emptyTitle="No payments found"
        emptyMessage="Submitted payments and manual entries will appear here."
        onRetry={() => void query.refetch()}
      >
        {(payments) => (
          <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs text-slate-500">
                <tr>
                  <th className="p-3">Booking</th>
                  <th className="p-3">Customer</th>
                  <th className="p-3">Method</th>
                  <th className="p-3">Amount</th>
                  <th className="p-3">Reference</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Submitted</th>
                  <th className="p-3">Action</th>
                </tr>
              </thead>
              <tbody>
                {payments.map((payment) => (
                  <React.Fragment key={payment.id}>
                    <tr className="border-t border-slate-100 hover:bg-slate-50">
                      <td className="p-3">
                        <Link to={`/owner/bookings/${payment.booking_id}`} className="font-semibold text-teal-700 hover:underline">
                          {payment.booking_number ?? "View"}
                        </Link>
                      </td>
                      <td className="p-3">{payment.customer_name ?? "—"}</td>
                      <td className="p-3 text-xs">{payment.method.replace(/_/g, " ")}</td>
                      <td className="p-3 font-semibold">{formatBDT(payment.amount)}</td>
                      <td className="p-3 text-xs text-slate-600">{payment.transaction_reference ?? payment.sender_number ?? "—"}</td>
                      <td className="p-3">
                        <Badge tone={payment.status === "VERIFIED" ? "teal" : payment.status === "REJECTED" ? "red" : "amber"}>
                          {payment.status}
                        </Badge>
                      </td>
                      <td className="p-3 text-xs text-slate-500">{formatDateTime(payment.created_at)}</td>
                      <td className="p-3">
                        {payment.status === "SUBMITTED" ? (
                          <div className="flex gap-2">
                            <button
                              type="button"
                              onClick={() => verify.mutate(payment.id)}
                              disabled={verify.isPending}
                              className="inline-flex items-center gap-1 px-2 py-1 text-[11px] font-semibold bg-teal-600 text-white rounded disabled:opacity-50"
                            >
                              <CheckCircle2 className="w-3 h-3" /> Verify
                            </button>
                            <button
                              type="button"
                              onClick={() => { setRejectingId(payment.id); setRejectReason(""); }}
                              className="inline-flex items-center gap-1 px-2 py-1 text-[11px] font-semibold border border-red-200 text-red-700 rounded"
                            >
                              <XCircle className="w-3 h-3" /> Reject
                            </button>
                          </div>
                        ) : (
                          <span className="text-[11px] text-slate-400">
                            {payment.rejection_reason ?? "Final"}
                          </span>
                        )}
                      </td>
                    </tr>
                    {rejectingId === payment.id && (
                      <tr className="border-t border-red-100 bg-red-50">
                        <td className="p-3" colSpan={8}>
                          <form
                            className="flex flex-wrap items-center gap-2"
                            onSubmit={(event) => {
                              event.preventDefault();
                              if (rejectReason.trim()) reject.mutate(payment.id);
                            }}
                          >
                            <input
                              aria-label="Rejection reason"
                              value={rejectReason}
                              onChange={(event) => setRejectReason(event.target.value)}
                              placeholder="Reason for rejection"
                              className="border border-red-200 rounded-lg px-3 py-2 text-xs flex-1 min-w-48"
                            />
                            <button
                              type="submit"
                              disabled={reject.isPending || !rejectReason.trim()}
                              className="px-3 py-2 text-xs font-semibold bg-red-600 text-white rounded-lg disabled:opacity-50"
                            >
                              Confirm rejection
                            </button>
                            <button type="button" onClick={() => setRejectingId(null)} className="px-3 py-2 text-xs border rounded-lg">
                              Cancel
                            </button>
                            <SubmitError message={reject.isError ? reject.error.message : null} />
                          </form>
                        </td>
                      </tr>
                    )}
                  </React.Fragment>
                ))}
              </tbody>
            </table>
            <div className="flex items-center justify-between p-3 border-t border-slate-100 text-xs">
              <button type="button" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))} className="px-3 py-1.5 border rounded-lg disabled:opacity-40">Previous</button>
              <button type="button" disabled={payments.length < PAGE_SIZE} onClick={() => setOffset(offset + PAGE_SIZE)} className="px-3 py-1.5 border rounded-lg disabled:opacity-40">Next</button>
            </div>
            <SubmitError message={verify.isError ? verify.error.message : null} />
          </div>
        )}
      </DataState>
    </div>
  );
};
