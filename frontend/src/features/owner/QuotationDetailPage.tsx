import React, { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowLeft, Printer, Send, CheckCircle2, TicketCheck } from "lucide-react";
import { apiClient } from "@/api/client";
import { Badge, DataState, PageHeader, SubmitError } from "@/components/ui";
import { formatBDT } from "@/lib/money";
import { formatDateTime } from "@/lib/dates";
import type { Booking, Quotation } from "@/types/domain";

const editSchema = z.object({
  travellers: z.coerce.number().int().min(1),
  price_per_traveller: z.coerce.number().min(0),
  discount: z.coerce.number().min(0),
  advance_required: z.coerce.number().min(0),
  valid_until: z.string().min(1),
  notes_terms: z.string().optional(),
});
type EditValues = z.infer<typeof editSchema>;

const toLocalInput = (iso: string) => {
  const date = new Date(iso);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60_000).toISOString().slice(0, 16);
};

export const QuotationDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [showEdit, setShowEdit] = useState(false);

  const query = useQuery<Quotation>({
    queryKey: ["owner", "quotation", id],
    queryFn: () => apiClient<Quotation>(`/api/v1/owner/quotations/${id}`),
    enabled: !!id,
  });

  const form = useForm<EditValues>({
    resolver: zodResolver(editSchema),
    defaultValues: {
      travellers: 1,
      price_per_traveller: 0,
      discount: 0,
      advance_required: 0,
      valid_until: "",
      notes_terms: "",
    },
  });

  React.useEffect(() => {
    if (!query.data) return;
    form.reset({
      travellers: query.data.travellers,
      price_per_traveller: query.data.price_per_traveller,
      discount: query.data.discount,
      advance_required: query.data.advance_required,
      valid_until: toLocalInput(query.data.valid_until),
      notes_terms: query.data.notes_terms ?? "",
    });
  }, [query.data, form]);

  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["owner", "quotation", id] });
    void queryClient.invalidateQueries({ queryKey: ["owner", "quotations"] });
  };

  const edit = useMutation({
    mutationFn: (values: EditValues) =>
      apiClient<Quotation>(`/api/v1/owner/quotations/${id}`, {
        method: "PUT",
        body: JSON.stringify({
          ...values,
          valid_until: new Date(values.valid_until).toISOString(),
        }),
      }),
    onSuccess: () => {
      setShowEdit(false);
      invalidate();
    },
  });
  const action = useMutation({
    mutationFn: (path: "send" | "accept") =>
      apiClient<Quotation>(`/api/v1/owner/quotations/${id}/${path}`, { method: "POST" }),
    onSuccess: invalidate,
  });
  const convert = useMutation({
    mutationFn: () =>
      apiClient<Booking>("/api/v1/owner/bookings", {
        method: "POST",
        body: JSON.stringify({ quotation_id: id, source: "PHONE" }),
      }),
    onSuccess: (booking) => navigate(`/owner/bookings/${booking.id}`),
  });

  return (
    <div className="space-y-6">
      <Link to="/owner/quotations" className="inline-flex items-center gap-1 text-xs text-teal-700">
        <ArrowLeft className="w-3.5 h-3.5" /> Back to quotations
      </Link>
      <DataState
        isLoading={query.isLoading}
        isError={query.isError}
        error={query.error}
        data={query.data}
        onRetry={() => void query.refetch()}
        emptyTitle="Quotation not found"
      >
        {(quote) => (
          <>
            <PageHeader
              title={`${quote.quotation_number} · v${quote.version}`}
              subtitle={`${quote.customer_name ?? "Customer"} · valid until ${formatDateTime(quote.valid_until)}`}
              actions={
                <>
                  <button
                    type="button"
                    onClick={() => setShowEdit((visible) => !visible)}
                    className="px-3 py-2 text-xs font-semibold border rounded-lg"
                  >
                    {showEdit ? "Cancel edit" : "Edit (new version)"}
                  </button>
                  <Link
                    to={`/owner/quotations/${quote.id}/print`}
                    className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold border rounded-lg"
                  >
                    <Printer className="w-3.5 h-3.5" /> Printable
                  </Link>
                  <button
                    type="button"
                    onClick={() => action.mutate("send")}
                    disabled={action.isPending || quote.status !== "DRAFT"}
                    className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold bg-slate-800 text-white rounded-lg disabled:opacity-50"
                  >
                    <Send className="w-3.5 h-3.5" /> Send
                  </button>
                  <button
                    type="button"
                    onClick={() => action.mutate("accept")}
                    disabled={action.isPending || quote.status !== "SENT"}
                    className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold bg-teal-600 text-white rounded-lg disabled:opacity-50"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" /> Approve
                  </button>
                  <button
                    type="button"
                    onClick={() => convert.mutate()}
                    disabled={convert.isPending || quote.status !== "ACCEPTED"}
                    className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold bg-emerald-700 text-white rounded-lg disabled:opacity-50"
                  >
                    <TicketCheck className="w-3.5 h-3.5" /> Convert to booking
                  </button>
                </>
              }
            />

            <div className="flex items-center gap-3">
              <Badge tone={quote.status === "ACCEPTED" ? "teal" : "amber"}>{quote.status}</Badge>
              <SubmitError
                message={
                  action.isError
                    ? action.error.message
                    : convert.isError
                      ? convert.error.message
                      : null
                }
              />
            </div>

            {showEdit && (
              <form
                noValidate
                onSubmit={form.handleSubmit((values) => edit.mutate(values))}
                className="bg-white rounded-2xl border border-slate-200 p-5 grid grid-cols-1 sm:grid-cols-2 gap-4"
              >
                {[
                  { name: "travellers" as const, label: "Travellers", type: "number" },
                  { name: "price_per_traveller" as const, label: "Price per traveller (BDT)", type: "number" },
                  { name: "discount" as const, label: "Discount (BDT)", type: "number" },
                  { name: "advance_required" as const, label: "Advance required (BDT)", type: "number" },
                ].map((field) => (
                  <label key={field.name} className="text-xs font-medium text-slate-700">
                    {field.label}
                    <input
                      type={field.type}
                      step="0.01"
                      {...form.register(field.name, { valueAsNumber: true })}
                      className="mt-1 w-full border rounded-lg px-3 py-2 text-sm"
                    />
                  </label>
                ))}
                <label className="text-xs font-medium text-slate-700">
                  Valid until
                  <input
                    type="datetime-local"
                    {...form.register("valid_until")}
                    className="mt-1 w-full border rounded-lg px-3 py-2 text-sm"
                  />
                </label>
                <label className="text-xs font-medium text-slate-700 sm:col-span-2">
                  Terms & notes
                  <textarea {...form.register("notes_terms")} rows={2} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
                </label>
                <div className="sm:col-span-2 flex items-center gap-3">
                  <button
                    type="submit"
                    disabled={edit.isPending}
                    className="px-4 py-2 text-sm font-semibold bg-teal-600 text-white rounded-lg disabled:opacity-60"
                  >
                    {edit.isPending ? "Saving..." : "Save new version"}
                  </button>
                  <SubmitError message={edit.isError ? edit.error.message : null} />
                </div>
              </form>
            )}

            <section className="bg-white rounded-2xl border border-slate-200 p-6 grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
              <div><p className="text-xs text-slate-500">Package</p><p className="font-semibold">{quote.package_title ?? "—"}</p></div>
              <div><p className="text-xs text-slate-500">Travellers</p><p className="font-semibold">{quote.travellers}</p></div>
              <div><p className="text-xs text-slate-500">Price per traveller</p><p className="font-semibold">{formatBDT(quote.price_per_traveller)}</p></div>
              <div><p className="text-xs text-slate-500">Discount</p><p className="font-semibold">{formatBDT(quote.discount)}</p></div>
              <div><p className="text-xs text-slate-500">Advance required</p><p className="font-semibold">{formatBDT(quote.advance_required)}</p></div>
              <div><p className="text-xs text-slate-500">Total (server-calculated)</p><p className="text-xl font-bold text-teal-700">{formatBDT(quote.total)}</p></div>
              {quote.notes_terms && (
                <div className="sm:col-span-2"><p className="text-xs text-slate-500">Terms & notes</p><p className="whitespace-pre-line">{quote.notes_terms}</p></div>
              )}
            </section>
          </>
        )}
      </DataState>
    </div>
  );
};
