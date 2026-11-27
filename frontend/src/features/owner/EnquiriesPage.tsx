import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Plus, Search } from "lucide-react";
import { apiClient } from "@/api/client";
import { Badge, DataState, PageHeader, SubmitError } from "@/components/ui";
import { formatDateTime } from "@/lib/dates";
import {
  ENQUIRY_SOURCES,
  ENQUIRY_STATUSES,
  type Enquiry,
  type EnquirySource,
  type EnquiryStatus,
} from "@/types/domain";

const PAGE_SIZE = 20;

const createSchema = z.object({
  customer_name: z.string().min(2, "Name is required"),
  phone: z.string().min(8, "A valid phone number is required"),
  email: z.union([z.string().email("Enter a valid email"), z.literal("")]),
  travellers: z.coerce.number().int().min(1, "At least one traveller"),
  source: z.enum(["WEBSITE", "PHONE", "WALK_IN", "REFERRAL", "OTHER"]),
  notes: z.string().optional(),
  preferred_date: z.string().optional(),
  follow_up_date: z.string().optional(),
});
type CreateValues = z.infer<typeof createSchema>;

const toneForStatus = (status: EnquiryStatus) => {
  if (status === "CONVERTED") return "teal" as const;
  if (status === "LOST" || status === "CLOSED") return "red" as const;
  if (status === "FOLLOW_UP" || status === "QUOTATION_SENT") return "amber" as const;
  return "slate" as const;
};

export const EnquiriesPage: React.FC = () => {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<EnquiryStatus | "">("");
  const [offset, setOffset] = useState(0);
  const [showCreate, setShowCreate] = useState(false);

  const query = useQuery<Enquiry[]>({
    queryKey: ["owner", "enquiries", search, status, offset],
    queryFn: () => {
      const params = new URLSearchParams({ limit: String(PAGE_SIZE), offset: String(offset) });
      if (search) params.set("search", search);
      if (status) params.set("status", status);
      return apiClient<Enquiry[]>(`/api/v1/owner/enquiries?${params.toString()}`);
    },
  });

  const form = useForm<CreateValues>({
    resolver: zodResolver(createSchema),
    defaultValues: {
      customer_name: "",
      phone: "",
      email: "",
      travellers: 1,
      source: "PHONE" as EnquirySource,
      notes: "",
      preferred_date: "",
      follow_up_date: "",
    },
  });

  const create = useMutation({
    mutationFn: (values: CreateValues) =>
      apiClient<Enquiry>("/api/v1/owner/enquiries", {
        method: "POST",
        body: JSON.stringify({
          customer_name: values.customer_name,
          phone: values.phone,
          email: values.email || null,
          travellers: Number(values.travellers),
          source: values.source,
          notes: values.notes || null,
          preferred_date: values.preferred_date ? new Date(values.preferred_date).toISOString() : null,
          follow_up_date: values.follow_up_date ? new Date(values.follow_up_date).toISOString() : null,
        }),
      }),
    onSuccess: (enquiry) => {
      setShowCreate(false);
      form.reset();
      void queryClient.invalidateQueries({ queryKey: ["owner", "enquiries"] });
      navigate(`/owner/enquiries/${enquiry.id}`);
    },
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="Enquiries"
        subtitle="Every website and manual enquiry in one queue."
        actions={
          <button
            type="button"
            onClick={() => setShowCreate((visible) => !visible)}
            className="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-semibold bg-teal-600 text-white rounded-lg hover:bg-teal-700"
          >
            <Plus className="w-4 h-4" /> {showCreate ? "Close form" : "Manual enquiry"}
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
            Customer name
            <input
              {...form.register("customer_name")}
              className="mt-1 w-full border rounded-lg px-3 py-2 text-sm"
            />
            {form.formState.errors.customer_name && (
              <span className="block text-red-600 text-[11px]">
                {form.formState.errors.customer_name.message}
              </span>
            )}
          </label>
          <label className="text-xs font-medium text-slate-700">
            Phone
            <input
              {...form.register("phone")}
              className="mt-1 w-full border rounded-lg px-3 py-2 text-sm"
            />
            {form.formState.errors.phone && (
              <span className="block text-red-600 text-[11px]">
                {form.formState.errors.phone.message}
              </span>
            )}
          </label>
          <label className="text-xs font-medium text-slate-700">
            Email (optional)
            <input
              type="email"
              {...form.register("email")}
              className="mt-1 w-full border rounded-lg px-3 py-2 text-sm"
            />
            {form.formState.errors.email && (
              <span className="block text-red-600 text-[11px]">
                {form.formState.errors.email.message}
              </span>
            )}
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
            Source
            <select {...form.register("source")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm">
              {ENQUIRY_SOURCES.map((source) => (
                <option key={source} value={source}>
                  {source.replace(/_/g, " ")}
                </option>
              ))}
            </select>
          </label>
          <label className="text-xs font-medium text-slate-700">
            Preferred travel date (optional)
            <input
              type="date"
              {...form.register("preferred_date")}
              className="mt-1 w-full border rounded-lg px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-medium text-slate-700">
            Follow-up date (optional)
            <input
              type="datetime-local"
              {...form.register("follow_up_date")}
              className="mt-1 w-full border rounded-lg px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-medium text-slate-700 sm:col-span-2">
            Notes
            <textarea {...form.register("notes")} rows={2} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
          </label>
          <div className="sm:col-span-2 flex items-center gap-3">
            <button
              type="submit"
              disabled={create.isPending}
              className="px-4 py-2 text-sm font-semibold bg-teal-600 text-white rounded-lg disabled:opacity-60"
            >
              {create.isPending ? "Saving..." : "Create enquiry"}
            </button>
            <SubmitError message={create.isError ? create.error.message : null} />
          </div>
        </form>
      )}

      <div className="bg-white rounded-2xl border border-slate-200 p-4 flex flex-col sm:flex-row gap-3">
        <div className="flex-1 relative">
          <Search className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
          <input
            aria-label="Search enquiries"
            value={search}
            onChange={(event) => {
              setSearch(event.target.value);
              setOffset(0);
            }}
            placeholder="Search name, phone or email"
            className="w-full pl-9 pr-3 py-2 border rounded-lg text-sm"
          />
        </div>
        <select
          aria-label="Filter by status"
          value={status}
          onChange={(event) => {
            setStatus(event.target.value as EnquiryStatus | "");
            setOffset(0);
          }}
          className="border rounded-lg px-3 py-2 text-sm"
        >
          <option value="">All statuses</option>
          {ENQUIRY_STATUSES.map((item) => (
            <option key={item} value={item}>
              {item.replace(/_/g, " ")}
            </option>
          ))}
        </select>
      </div>

      <DataState
        isLoading={query.isLoading}
        isError={query.isError}
        error={query.error}
        data={query.data}
        isEmpty={query.data?.length === 0}
        emptyTitle="No enquiries found"
        emptyMessage="Adjust the filters or create a manual enquiry."
        onRetry={() => void query.refetch()}
      >
        {(enquiries) => (
          <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
            <div className="hidden md:block overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-slate-50 text-left text-xs text-slate-500">
                  <tr>
                    <th className="p-3">Customer</th>
                    <th className="p-3">Phone</th>
                    <th className="p-3">Source</th>
                    <th className="p-3">Package</th>
                    <th className="p-3">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {enquiries.map((enquiry) => (
                    <tr key={enquiry.id} className="border-t border-slate-100 hover:bg-slate-50">
                      <td className="p-3">
                        <Link
                          to={`/owner/enquiries/${enquiry.id}`}
                          className="font-semibold text-teal-700 hover:underline"
                        >
                          {enquiry.customer_name}
                        </Link>
                      </td>
                      <td className="p-3 text-xs text-slate-600">{enquiry.phone_normalized ?? "—"}</td>
                      <td className="p-3 text-xs text-slate-600">{enquiry.source.replace(/_/g, " ")}</td>
                      <td className="p-3 text-xs text-slate-600">{enquiry.package_title ?? "—"}</td>
                      <td className="p-3">
                        <Badge tone={toneForStatus(enquiry.status)}>
                          {enquiry.status.replace(/_/g, " ")}
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="md:hidden divide-y divide-slate-100">
              {enquiries.map((enquiry) => (
                <Link
                  key={enquiry.id}
                  to={`/owner/enquiries/${enquiry.id}`}
                  className="block p-4 space-y-2 hover:bg-slate-50"
                >
                  <div className="flex items-start justify-between gap-3">
                    <span className="font-semibold text-slate-900">{enquiry.customer_name}</span>
                    <Badge tone={toneForStatus(enquiry.status)}>
                      {enquiry.status.replace(/_/g, " ")}
                    </Badge>
                  </div>
                  <dl className="grid grid-cols-[auto,1fr] gap-x-3 gap-y-1 text-xs">
                    <dt className="text-slate-500">Phone</dt>
                    <dd className="text-slate-800 break-all">{enquiry.phone_normalized ?? "—"}</dd>
                    <dt className="text-slate-500">Source</dt>
                    <dd className="text-slate-800">{enquiry.source.replace(/_/g, " ")}</dd>
                    <dt className="text-slate-500">Package</dt>
                    <dd className="text-slate-800">{enquiry.package_title ?? "—"}</dd>
                    <dt className="text-slate-500">Received</dt>
                    <dd className="text-slate-800">{formatDateTime(enquiry.created_at)}</dd>
                  </dl>
                </Link>
              ))}
            </div>

            <div className="flex items-center justify-between p-3 border-t border-slate-100 text-xs">
              <button
                type="button"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                className="px-3 py-1.5 border rounded-lg disabled:opacity-40"
              >
                Previous
              </button>
              <span className="text-slate-500">Page {Math.floor(offset / PAGE_SIZE) + 1}</span>
              <button
                type="button"
                disabled={enquiries.length < PAGE_SIZE}
                onClick={() => setOffset(offset + PAGE_SIZE)}
                className="px-3 py-1.5 border rounded-lg disabled:opacity-40"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </DataState>
    </div>
  );
};
