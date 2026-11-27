import React from "react";
import { useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/api/client";
import { DataState } from "@/components/ui";
import { formatBDT } from "@/lib/money";
import { formatDate, formatDateTime } from "@/lib/dates";
import type { Quotation } from "@/types/domain";

export const PrintableQuotationPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const query = useQuery<Quotation>({
    queryKey: ["owner", "quotation", id],
    queryFn: () => apiClient<Quotation>(`/api/v1/owner/quotations/${id}`),
    enabled: !!id,
  });

  return (
    <div className="max-w-3xl mx-auto py-10 px-4">
      <div className="mb-6 flex justify-end print:hidden">
        <button
          type="button"
          onClick={() => window.print()}
          className="px-4 py-2 text-sm font-semibold bg-teal-600 text-white rounded-lg"
        >
          Print quotation
        </button>
      </div>
      <DataState
        isLoading={query.isLoading}
        isError={query.isError}
        error={query.error}
        data={query.data}
        onRetry={() => void query.refetch()}
        emptyTitle="Quotation not found"
      >
        {(quote) => (
          <article className="bg-white border border-slate-200 rounded-2xl p-10 space-y-6 text-slate-800">
            <header className="flex items-start justify-between border-b pb-6">
              <div>
                <h1 className="text-2xl font-extrabold">GhuraGhuri Travel Desk</h1>
                <p className="text-xs text-slate-500 mt-1">Quotation · {quote.quotation_number} · v{quote.version}</p>
              </div>
              <p className="text-xs text-slate-500">Generated {formatDateTime(new Date().toISOString())}</p>
            </header>
            <section className="grid grid-cols-2 gap-4 text-sm">
              <div><p className="text-xs text-slate-500">Customer</p><p className="font-semibold">{quote.customer_name ?? "—"}</p></div>
              <div><p className="text-xs text-slate-500">Package</p><p className="font-semibold">{quote.package_title ?? "—"}</p></div>
              <div><p className="text-xs text-slate-500">Travellers</p><p>{quote.travellers}</p></div>
              <div><p className="text-xs text-slate-500">Valid until</p><p>{formatDateTime(quote.valid_until)}</p></div>
            </section>
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs text-slate-500">
                <tr><th className="p-2">Description</th><th className="p-2 text-right">Amount</th></tr>
              </thead>
              <tbody>
                <tr className="border-b"><td className="p-2">Price per traveller × {quote.travellers}</td><td className="p-2 text-right">{formatBDT(quote.price_per_traveller)}</td></tr>
                <tr className="border-b"><td className="p-2">Discount</td><td className="p-2 text-right">{formatBDT(quote.discount)}</td></tr>
                <tr className="border-b font-bold"><td className="p-2">Total</td><td className="p-2 text-right">{formatBDT(quote.total)}</td></tr>
                <tr><td className="p-2">Advance required</td><td className="p-2 text-right">{formatBDT(quote.advance_required)}</td></tr>
              </tbody>
            </table>
            {quote.notes_terms && <p className="text-sm whitespace-pre-line border-t pt-4">{quote.notes_terms}</p>}
            <footer className="border-t pt-4 text-xs text-slate-500">
              Issued {formatDate(quote.created_at)} · Status {quote.status}
            </footer>
          </article>
        )}
      </DataState>
    </div>
  );
};
