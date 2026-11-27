import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { Plus, Search } from "lucide-react";
import { apiClient } from "@/api/client";
import { Badge, DataState, PageHeader, SubmitError } from "@/components/ui";
import { formatBDT } from "@/lib/money";
import { formatDate } from "@/lib/dates";
import {
  BOOKING_STATUSES,
  type Booking,
  type BookingStatus,
  type Departure,
} from "@/types/domain";

const PAGE_SIZE = 20;

const createSchema = z.object({
  customer_name: z.string().min(2, "Enter a customer name or UUID"),
  phone: z.string().min(8, "A valid phone number is required"),
  departure_id: z.string().min(1, "Select a departure"),
  travellers: z.coerce.number().int().min(1),
  source: z.enum(["PHONE", "WALK_IN", "REFERRAL", "OTHER", "WEBSITE"]),
  price_per_traveller: z.string().optional(),
  advance_required: z.string().optional(),
  notes: z.string().optional(),
});
type CreateValues = z.infer<typeof createSchema>;

export const BookingsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<BookingStatus | "">("");
  const [offset, setOffset] = useState(0);
  const [showCreate, setShowCreate] = useState(false);

  const query = useQuery<Booking[]>({
    queryKey: ["owner", "bookings", search, status, offset],
    queryFn: () => {
      const params = new URLSearchParams({ limit: String(PAGE_SIZE), offset: String(offset) });
      if (search) params.set("search", search);
      if (status) params.set("status", status);
      return apiClient<Booking[]>(`/api/v1/owner/bookings?${params.toString()}`);
    },
  });

  const departures = useQuery<Departure[]>({
    queryKey: ["owner", "departures", "all"],
    queryFn: () => apiClient<Departure[]>("/api/v1/owner/departures?limit=100"),
    enabled: showCreate,
  });

  const form = useForm<CreateValues>({
    resolver: zodResolver(createSchema),
    defaultValues: {
      customer_name: "",
      phone: "",
      departure_id: "",
      travellers: 1,
      source: "PHONE",
      price_per_traveller: "",
      advance_required: "",
      notes: "",
    },
  });

  const create = useMutation({
    mutationFn: (values: CreateValues) =>
      apiClient<Booking>("/api/v1/owner/bookings", {
        method: "POST",
        body: JSON.stringify({
          customer_name: values.customer_name,
          phone: values.phone,
          departure_id: values.departure_id,
          travellers: Number(values.travellers),
          source: values.source,
          price_per_traveller: values.price_per_traveller || null,
          advance_required: values.advance_required || null,
          notes: values.notes || null,
        }),
      }),
    onSuccess: (booking) => {
      setShowCreate(false);
      form.reset();
      void queryClient.invalidateQueries({ queryKey: ["owner", "bookings"] });
      window.location.assign(`/owner/bookings/${booking.id}`);
    },
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="Bookings"
        subtitle="Seats, holds and payment status across all booking sources."
        actions={
          <button
            type="button"
            onClick={() => setShowCreate((visible) => !visible)}
            className="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-semibold bg-teal-600 text-white rounded-lg"
          >
            <Plus className="w-4 h-4" /> Manual booking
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
            <input {...form.register("customer_name")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
            {form.formState.errors.customer_name && (
              <span className="text-red-600 text-[11px]">{form.formState.errors.customer_name.message}</span>
            )}
          </label>
          <label className="text-xs font-medium text-slate-700">
            Phone
            <input {...form.register("phone")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
            {form.formState.errors.phone && (
              <span className="text-red-600 text-[11px]">{form.formState.errors.phone.message}</span>
            )}
          </label>
          <label className="text-xs font-medium text-slate-700">
            Departure
            <select {...form.register("departure_id")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm">
              <option value="">Select departure</option>
              {departures.data?.map((dep) => (
                <option key={dep.id} value={dep.id}>
                  {dep.package_title ?? dep.package_id} · {dep.departure_date} · {dep.available_seats} seats
                </option>
              ))}
            </select>
            {form.formState.errors.departure_id && (
              <span className="text-red-600 text-[11px]">{form.formState.errors.departure_id.message}</span>
            )}
          </label>
          <label className="text-xs font-medium text-slate-700">
            Travellers
            <input type="number" min={1} {...form.register("travellers")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
          </label>
          <label className="text-xs font-medium text-slate-700">
            Source
            <select {...form.register("source")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm">
              {["PHONE", "WALK_IN", "REFERRAL", "OTHER", "WEBSITE"].map((source) => (
                <option key={source} value={source}>{source.replace(/_/g, " ")}</option>
              ))}
            </select>
          </label>
          <label className="text-xs font-medium text-slate-700">
            Price per traveller (optional BDT)
            <input type="number" min={0} step="0.01" {...form.register("price_per_traveller")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
          </label>
          <label className="text-xs font-medium text-slate-700">
            Advance required (optional BDT)
            <input type="number" min={0} step="0.01" {...form.register("advance_required")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
          </label>
          <label className="text-xs font-medium text-slate-700">
            Notes
            <input {...form.register("notes")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
          </label>
          <div className="sm:col-span-2 flex items-center gap-3">
            <button
              type="submit"
              disabled={create.isPending}
              className="px-4 py-2 text-sm font-semibold bg-teal-600 text-white rounded-lg disabled:opacity-60"
            >
              {create.isPending ? "Reserving seats..." : "Create booking"}
            </button>
            <SubmitError message={create.isError ? create.error.message : null} />
          </div>
        </form>
      )}

      <div className="bg-white rounded-2xl border border-slate-200 p-4 flex flex-col sm:flex-row gap-3">
        <div className="flex-1 relative">
          <Search className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
          <input
            aria-label="Search bookings"
            value={search}
            onChange={(event) => { setSearch(event.target.value); setOffset(0); }}
            placeholder="Search booking number or customer"
            className="w-full pl-9 pr-3 py-2 border rounded-lg text-sm"
          />
        </div>
        <select
          aria-label="Filter bookings by status"
          value={status}
          onChange={(event) => { setStatus(event.target.value as BookingStatus | ""); setOffset(0); }}
          className="border rounded-lg px-3 py-2 text-sm"
        >
          <option value="">All statuses</option>
          {BOOKING_STATUSES.map((item) => (
            <option key={item} value={item}>{item.replace(/_/g, " ")}</option>
          ))}
        </select>
      </div>

      <DataState
        isLoading={query.isLoading}
        isError={query.isError}
        error={query.error}
        data={query.data}
        isEmpty={query.data?.length === 0}
        emptyTitle="No bookings found"
        emptyMessage="Create a manual booking or convert an accepted quotation."
        onRetry={() => void query.refetch()}
      >
        {(bookings) => (
          <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs text-slate-500">
                <tr>
                  <th className="p-3">Number</th>
                  <th className="p-3">Customer</th>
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
                      <Link to={`/owner/bookings/${booking.id}`} className="font-semibold text-teal-700 hover:underline">
                        {booking.booking_number}
                      </Link>
                    </td>
                    <td className="p-3">{booking.customer_name ?? "—"}</td>
                    <td className="p-3 text-xs">{booking.package_title ?? "—"}</td>
                    <td className="p-3 text-xs">{formatDate(booking.departure_date ?? null)}</td>
                    <td className="p-3"><Badge tone={booking.status === "CONFIRMED" ? "teal" : "amber"}>{booking.status.replace(/_/g, " ")}</Badge></td>
                    <td className="p-3">{formatBDT(booking.total_amount)}</td>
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
