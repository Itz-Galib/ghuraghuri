import React, { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { FilePlus2 } from "lucide-react";
import { apiClient } from "@/api/client";
import { Badge, DataState, PageHeader, SubmitError } from "@/components/ui";
import { formatBDT } from "@/lib/money";
import { formatDateTime } from "@/lib/dates";
import type { Departure, Enquiry, PackageListItem, Quotation } from "@/types/domain";

const quoteSchema = z.object({
  enquiry_id: z.string().min(1, "Select an enquiry"),
  package_id: z.string().min(1, "Select a package"),
  departure_id: z.string().optional(),
  travellers: z.coerce.number().int().min(1),
  price_per_traveller: z.coerce.number().min(0),
  discount: z.coerce.number().min(0),
  advance_required: z.coerce.number().min(0),
  valid_until: z.string().min(1, "Choose a valid-until date"),
  notes_terms: z.string().optional(),
});
type QuoteValues = z.infer<typeof quoteSchema>;

const toLocalInput = (iso: string | null | undefined) => {
  if (!iso) return "";
  const date = new Date(iso);
  const offset = date.getTimezoneOffset() * 60_000;
  return new Date(date.getTime() - offset).toISOString().slice(0, 16);
};

export const QuotationsPage: React.FC = () => {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();
  const enquiryParam = searchParams.get("enquiry") ?? "";
  const [showCreate, setShowCreate] = useState(Boolean(enquiryParam));

  const quotes = useQuery<Quotation[]>({
    queryKey: ["owner", "quotations", enquiryParam],
    queryFn: () =>
      apiClient<Quotation[]>(
        `/api/v1/owner/quotations${enquiryParam ? `?enquiry_id=${enquiryParam}` : ""}`
      ),
  });
  const enquiries = useQuery<Enquiry[]>({
    queryKey: ["owner", "enquiries", "all"],
    queryFn: () => apiClient<Enquiry[]>("/api/v1/owner/enquiries?limit=100"),
    enabled: showCreate,
  });
  const packages = useQuery<PackageListItem[]>({
    queryKey: ["owner", "packages", "all"],
    queryFn: () => apiClient<PackageListItem[]>("/api/v1/owner/packages?limit=100"),
    enabled: showCreate,
  });
  const departures = useQuery<Departure[]>({
    queryKey: ["owner", "departures", "all"],
    queryFn: () => apiClient<Departure[]>("/api/v1/owner/departures?limit=100"),
    enabled: showCreate,
  });

  const form = useForm<QuoteValues>({
    resolver: zodResolver(quoteSchema),
    defaultValues: {
      enquiry_id: enquiryParam,
      package_id: "",
      departure_id: "",
      travellers: 1,
      price_per_traveller: 0,
      discount: 0,
      advance_required: 0,
      valid_until: toLocalInput(new Date(Date.now() + 7 * 86_400_000).toISOString()),
      notes_terms: "",
    },
  });

  const selectedPackage = packages.data?.find((item) => item.id === form.watch("package_id"));

  const create = useMutation({
    mutationFn: (values: QuoteValues) =>
      apiClient<Quotation>("/api/v1/owner/quotations", {
        method: "POST",
        body: JSON.stringify({
          enquiry_id: values.enquiry_id,
          package_id: values.package_id,
          departure_id: values.departure_id || null,
          travellers: Number(values.travellers),
          price_per_traveller: values.price_per_traveller,
          discount: values.discount,
          advance_required: values.advance_required,
          valid_until: new Date(values.valid_until).toISOString(),
          notes_terms: values.notes_terms || null,
        }),
      }),
    onSuccess: (quotation) => {
      void queryClient.invalidateQueries({ queryKey: ["owner", "quotations"] });
      navigate(`/owner/quotations/${quotation.id}`);
    },
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="Quotations"
        subtitle="Prepare, approve and convert quotations into bookings."
        actions={
          <button
            type="button"
            onClick={() => setShowCreate((visible) => !visible)}
            className="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-semibold bg-teal-600 text-white rounded-lg"
          >
            <FilePlus2 className="w-4 h-4" /> New quotation
          </button>
        }
      />

      {showCreate && (
        <form
          noValidate
          onSubmit={form.handleSubmit((values) => create.mutate(values))}
          className="bg-white rounded-2xl border border-slate-200 p-5 grid grid-cols-1 sm:grid-cols-2 gap-4"
        >
          <label className="text-xs font-medium text-slate-700">
            Enquiry
            <select
              {...form.register("enquiry_id", {
                onChange: (event) => {
                  const selected = enquiries.data?.find((item) => item.id === event.target.value);
                  if (selected) form.setValue("travellers", selected.travellers);
                },
              })}
              className="mt-1 w-full border rounded-lg px-3 py-2 text-sm"
            >
              <option value="">Select enquiry</option>
              {enquiries.data?.map((enquiry) => (
                <option key={enquiry.id} value={enquiry.id}>
                  {enquiry.customer_name} · {enquiry.travellers} traveller(s)
                </option>
              ))}
            </select>
            {form.formState.errors.enquiry_id && (
              <span className="text-red-600 text-[11px]">{form.formState.errors.enquiry_id.message}</span>
            )}
          </label>
          <label className="text-xs font-medium text-slate-700">
            Package
            <select
              {...form.register("package_id")}
              onChange={(event) => {
                form.setValue("package_id", event.target.value);
                const pkg = packages.data?.find((item) => item.id === event.target.value);
                if (pkg) {
                  // Prices come from the server; no client-side money arithmetic.
                  form.setValue("price_per_traveller", pkg.final_price);
                }
              }}
              className="mt-1 w-full border rounded-lg px-3 py-2 text-sm"
            >
              <option value="">Select package</option>
              {packages.data?.map((pkg) => (
                <option key={pkg.id} value={pkg.id}>
                  {pkg.title} · {formatBDT(pkg.final_price)}
                </option>
              ))}
            </select>
            {form.formState.errors.package_id && (
              <span className="text-red-600 text-[11px]">{form.formState.errors.package_id.message}</span>
            )}
          </label>
          <label className="text-xs font-medium text-slate-700">
            Departure (optional)
            <select {...form.register("departure_id")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm">
              <option value="">No fixed departure</option>
              {departures.data
                ?.filter((dep) => !selectedPackage || dep.package_id === selectedPackage.id)
                .map((dep) => (
                  <option key={dep.id} value={dep.id}>
                    {dep.departure_date} · {dep.available_seats} seats
                  </option>
                ))}
            </select>
          </label>
          <label className="text-xs font-medium text-slate-700">
            Travellers
            <input
              type="number"
              min={1}
              {...form.register("travellers")}
              className="mt-1 w-full border rounded-lg px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-medium text-slate-700">
            Price per traveller (BDT)
            <input
              type="number"
              min={0}
              step="0.01"
              {...form.register("price_per_traveller")}
              className="mt-1 w-full border rounded-lg px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-medium text-slate-700">
            Discount (BDT)
            <input
              type="number"
              min={0}
              step="0.01"
              {...form.register("discount")}
              className="mt-1 w-full border rounded-lg px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-medium text-slate-700">
            Advance required (BDT)
            <input
              type="number"
              min={0}
              step="0.01"
              {...form.register("advance_required")}
              className="mt-1 w-full border rounded-lg px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-medium text-slate-700">
            Valid until
            <input
              type="datetime-local"
              {...form.register("valid_until")}
              className="mt-1 w-full border rounded-lg px-3 py-2 text-sm"
            />
            {form.formState.errors.valid_until && (
              <span className="text-red-600 text-[11px]">{form.formState.errors.valid_until.message}</span>
            )}
          </label>
          <label className="text-xs font-medium text-slate-700 sm:col-span-2">
            Terms & notes
            <textarea {...form.register("notes_terms")} rows={2} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
          </label>
          <div className="sm:col-span-2 flex items-center gap-3">
            <button
              type="submit"
              disabled={create.isPending}
              className="px-4 py-2 text-sm font-semibold bg-teal-600 text-white rounded-lg disabled:opacity-60"
            >
              {create.isPending ? "Saving..." : "Create quotation"}
            </button>
            <SubmitError message={create.isError ? create.error.message : null} />
          </div>
        </form>
      )}

      <DataState
        isLoading={quotes.isLoading}
        isError={quotes.isError}
        error={quotes.error}
        data={quotes.data}
        isEmpty={quotes.data?.length === 0}
        emptyTitle="No quotations yet"
        emptyMessage="Create one from an enquiry to start the approval flow."
        onRetry={() => void quotes.refetch()}
      >
        {(items) => (
          <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs text-slate-500">
                <tr>
                  <th className="p-3">Number</th>
                  <th className="p-3">Customer</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Version</th>
                  <th className="p-3">Total</th>
                  <th className="p-3">Valid until</th>
                </tr>
              </thead>
              <tbody>
                {items.map((quote) => (
                  <tr key={quote.id} className="border-t border-slate-100 hover:bg-slate-50">
                    <td className="p-3">
                      <Link
                        to={`/owner/quotations/${quote.id}`}
                        className="font-semibold text-teal-700 hover:underline"
                      >
                        {quote.quotation_number}
                      </Link>
                    </td>
                    <td className="p-3">{quote.customer_name ?? "—"}</td>
                    <td className="p-3"><Badge tone={quote.status === "ACCEPTED" ? "teal" : "amber"}>{quote.status}</Badge></td>
                    <td className="p-3">v{quote.version}</td>
                    <td className="p-3 font-semibold">{formatBDT(quote.total)}</td>
                    <td className="p-3 text-xs text-slate-500">{formatDateTime(quote.valid_until)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </DataState>
    </div>
  );
};
