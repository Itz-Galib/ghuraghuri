import React, { useState } from "react";
import { useLocation, useNavigate, useParams, Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { useAuth } from "@/features/auth/AuthContext";
import { apiClient } from "@/api/client";
import { Badge, DataState, SubmitError } from "@/components/ui";
import { formatBDT } from "@/lib/money";
import { formatDate, formatDateTime } from "@/lib/dates";
import {
  Compass,
  MapPin,
  Calendar,
  Check,
  X,
  AlertCircle,
  FileText,
  Clock,
  ArrowRight,
  TicketCheck,
} from "lucide-react";
import type { Booking, Departure, PackageDetail as PackageDetailData } from "@/types/domain";

const bookingSchema = z.object({
  travellers: z.coerce.number().int().min(1, "At least one traveller is required"),
  notes: z.string().optional(),
});
type BookingValues = z.infer<typeof bookingSchema>;

export const PackageDetailPage: React.FC = () => {
  const { slug } = useParams<{ slug: string }>();
  const location = useLocation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const [selectedImage, setSelectedImage] = useState<string | null>(null);
  const [selectedDeparture, setSelectedDeparture] = useState<string | null>(null);

  const packageQuery = useQuery<PackageDetailData>({
    queryKey: ["package-detail", slug],
    queryFn: () => apiClient<PackageDetailData>(`/api/v1/public/packages/${slug}`),
    enabled: !!slug,
  });

  const departureQuery = useQuery<Departure[]>({
    queryKey: ["package-departures", slug],
    queryFn: () => apiClient<Departure[]>(`/api/v1/public/packages/${slug}/departures`),
    enabled: !!slug,
  });

  const form = useForm<BookingValues>({
    resolver: zodResolver(bookingSchema),
    defaultValues: { travellers: 1, notes: "" },
  });

  const createBooking = useMutation({
    mutationFn: (values: BookingValues) =>
      apiClient<Booking>("/api/v1/customer/bookings", {
        method: "POST",
        headers: { "Idempotency-Key": window.crypto.randomUUID() },
        body: JSON.stringify({
          departure_id: selectedDeparture,
          travellers: Number(values.travellers),
          notes: values.notes?.trim() || null,
        }),
      }),
    onSuccess: (booking) => {
      void queryClient.invalidateQueries({ queryKey: ["package-departures", slug] });
      void queryClient.invalidateQueries({ queryKey: ["customer", "bookings"] });
      navigate(`/account/bookings/${booking.id}`);
    },
  });

  if (packageQuery.isLoading) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-16 text-center">
        <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-teal-600 mx-auto"></div>
        <p className="text-sm text-slate-500 mt-4">Loading tour package details...</p>
      </div>
    );
  }

  if (packageQuery.isError || !packageQuery.data) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-16 text-center">
        <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-3" />
        <h2 className="text-xl font-bold text-slate-900">Tour Package Not Found</h2>
        <p className="text-sm text-slate-500 mt-1 mb-6">
          {packageQuery.error?.message ?? "The requested tour package is unavailable or has been archived."}
        </p>
        <button
          type="button"
          onClick={() => void packageQuery.refetch()}
          className="inline-flex items-center px-4 py-2 bg-teal-600 text-white font-medium rounded-lg text-sm mr-2"
        >
          Try again
        </button>
        <Link
          to="/tours"
          className="inline-flex items-center px-4 py-2 border border-slate-300 text-slate-700 font-medium rounded-lg text-sm"
        >
          Browse All Tours
        </Link>
      </div>
    );
  }

  const packageData = packageQuery.data;
  // Money is always taken from server-calculated fields; no client arithmetic.
  const displayPrice = packageData.final_price;
  const activeImage = selectedImage || packageData.cover_image_url || (packageData.images[0]?.url ?? null);
  const isCustomer = user?.role === "CUSTOMER";

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-12">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 border-b border-slate-200 pb-6">
        <div className="space-y-2">
          <div className="flex items-center gap-2 text-xs font-semibold text-teal-700 bg-teal-50 px-2.5 py-1 rounded-full w-fit">
            <MapPin className="w-3.5 h-3.5" />
            <span>{packageData.destination}</span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-slate-900 tracking-tight">
            {packageData.title}
          </h1>
          <p className="text-sm text-slate-500 flex items-center gap-2">
            <Calendar className="w-4 h-4" />
            <span>{packageData.itinerary_days.length} Days Itinerary</span>
          </p>
        </div>

        <div className="text-left md:text-right bg-slate-50 p-4 rounded-xl md:bg-transparent md:p-0">
          <p className="text-xs text-slate-500 font-medium">Tour Price per Person</p>
          <div className="flex items-baseline gap-2 md:justify-end">
            <span className="text-3xl font-extrabold text-teal-700">{formatBDT(displayPrice)}</span>
            {packageData.discount > 0 && (
              <span className="text-sm text-slate-400 line-through">
                {formatBDT(packageData.base_price)}
              </span>
            )}
          </div>
          {packageData.advance_amount != null && (
            <p className="text-xs text-slate-500 mt-1">
              Advance required: <span className="font-semibold text-slate-700">{formatBDT(packageData.advance_amount)}</span>
            </p>
          )}
        </div>
      </div>

      <div className="space-y-3">
        <div className="h-80 sm:h-[450px] bg-slate-100 rounded-2xl overflow-hidden shadow-sm relative">
          {activeImage ? (
            <img src={activeImage} alt={packageData.title} className="w-full h-full object-cover transition-all" />
          ) : (
            <div className="w-full h-full flex items-center justify-center text-slate-400">
              <Compass className="w-16 h-16 text-slate-300" />
            </div>
          )}
        </div>
        {packageData.images.length > 1 && (
          <div className="flex gap-3 overflow-x-auto pb-2">
            {packageData.images.map((img) => (
              <button
                key={img.id}
                type="button"
                onClick={() => setSelectedImage(img.url ?? null)}
                className={`w-20 h-16 rounded-lg overflow-hidden shrink-0 border-2 transition-all ${
                  activeImage === img.url ? "border-teal-600 scale-105" : "border-transparent opacity-70 hover:opacity-100"
                }`}
              >
                <img src={img.url || ""} alt={img.caption || ""} className="w-full h-full object-cover" />
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-10">
        <div className="lg:col-span-2 space-y-10">
          {packageData.description && (
            <section className="space-y-3">
              <h2 className="text-xl font-bold text-slate-900">Trip Overview</h2>
              <div className="prose prose-slate max-w-none text-slate-600 text-sm leading-relaxed whitespace-pre-line">
                {packageData.description}
              </div>
            </section>
          )}

          <section className="space-y-4">
            <h2 className="text-xl font-bold text-slate-900 flex items-center gap-2">
              <Calendar className="w-5 h-5 text-teal-600" /> Day-by-Day Itinerary
            </h2>
            <div className="space-y-4 border-l-2 border-teal-200 pl-6 ml-3">
              {packageData.itinerary_days.map((day) => (
                <div key={day.id} className="relative space-y-1">
                  <div className="absolute -left-[31px] top-1.5 w-3 h-3 bg-teal-600 rounded-full border-2 border-white shadow-sm"></div>
                  <span className="text-xs font-bold uppercase tracking-wider text-teal-700 bg-teal-50 px-2 py-0.5 rounded">
                    Day {day.day_number}
                  </span>
                  <h3 className="font-bold text-slate-900 text-base">{day.title}</h3>
                  <p className="text-sm text-slate-600 leading-relaxed whitespace-pre-line">{day.description}</p>
                  {(day.accommodation || day.meals) && (
                    <div className="flex flex-wrap gap-4 pt-2 text-xs text-slate-500">
                      {day.accommodation && <span><strong className="text-slate-700">Stay:</strong> {day.accommodation}</span>}
                      {day.meals && <span><strong className="text-slate-700">Meals:</strong> {day.meals}</span>}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </section>

          <section className="grid grid-cols-1 sm:grid-cols-2 gap-6 pt-4 border-t border-slate-200">
            <div className="space-y-3 bg-emerald-50/50 border border-emerald-100 p-5 rounded-2xl">
              <h3 className="font-bold text-slate-900 text-sm flex items-center gap-2 text-emerald-800">
                <Check className="w-4 h-4 text-emerald-600" /> Inclusions
              </h3>
              <ul className="space-y-2 text-xs text-slate-700">
                {packageData.inclusions.map((inc) => (
                  <li key={inc.id} className="flex items-start gap-2">
                    <Check className="w-3.5 h-3.5 text-emerald-600 shrink-0 mt-0.5" />
                    <span>{inc.item}</span>
                  </li>
                ))}
                {packageData.inclusions.length === 0 && <li className="text-slate-400">Standard transport and guided assistance.</li>}
              </ul>
            </div>
            <div className="space-y-3 bg-rose-50/50 border border-rose-100 p-5 rounded-2xl">
              <h3 className="font-bold text-slate-900 text-sm flex items-center gap-2 text-rose-800">
                <X className="w-4 h-4 text-rose-600" /> Exclusions
              </h3>
              <ul className="space-y-2 text-xs text-slate-700">
                {packageData.exclusions.map((exc) => (
                  <li key={exc.id} className="flex items-start gap-2">
                    <X className="w-3.5 h-3.5 text-rose-600 shrink-0 mt-0.5" />
                    <span>{exc.item}</span>
                  </li>
                ))}
                {packageData.exclusions.length === 0 && <li className="text-slate-400">Personal tips and extra activities.</li>}
              </ul>
            </div>
          </section>

          {(packageData.booking_policy || packageData.cancellation_policy) && (
            <section className="space-y-4 pt-4 border-t border-slate-200">
              <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
                <FileText className="w-5 h-5 text-slate-600" /> Policies & Terms
              </h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs text-slate-600">
                {packageData.booking_policy && (
                  <div className="p-4 bg-slate-50 rounded-xl">
                    <h4 className="font-semibold text-slate-800 mb-1">Booking Policy</h4>
                    <p className="whitespace-pre-line">{packageData.booking_policy}</p>
                  </div>
                )}
                {packageData.cancellation_policy && (
                  <div className="p-4 bg-slate-50 rounded-xl">
                    <h4 className="font-semibold text-slate-800 mb-1">Cancellation Policy</h4>
                    <p className="whitespace-pre-line">{packageData.cancellation_policy}</p>
                  </div>
                )}
              </div>
            </section>
          )}
        </div>

        <div className="space-y-6">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-6 sticky top-24">
            <div>
              <h3 className="font-bold text-slate-900 text-lg flex items-center gap-2">
                <Calendar className="w-5 h-5 text-teal-600" /> Guaranteed Departures
              </h3>
              <p className="text-xs text-slate-500 mt-1">
                Select an open departure to reserve seats through the booking service.
              </p>
            </div>

            <DataState
              isLoading={departureQuery.isLoading}
              isError={departureQuery.isError}
              error={departureQuery.error}
              data={departureQuery.data}
              isEmpty={departureQuery.data?.length === 0}
              emptyTitle="No open departures"
              emptyMessage="Request custom dates using the enquiry form."
              onRetry={() => void departureQuery.refetch()}
            >
              {(departures) => (
                <div className="space-y-3">
                  {departures.map((dep) => {
                    const canBook = dep.status === "OPEN" && dep.available_seats > 0;
                    return (
                      <div key={dep.id} className="p-3.5 border border-slate-200 rounded-xl space-y-2 hover:border-teal-500 transition-colors">
                        <div className="flex items-center justify-between">
                          <span className="font-bold text-sm text-slate-900">{formatDate(dep.departure_date)}</span>
                          <span className="text-xs font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full">
                            {dep.available_seats} seats left
                          </span>
                        </div>
                        <div className="text-[11px] text-slate-500 flex items-center justify-between">
                          <span>Return: {formatDate(dep.return_date)}</span>
                          <span>Price: <strong className="text-slate-800">{formatBDT(dep.price_override ?? displayPrice)}</strong></span>
                        </div>
                        <div className="text-[10px] text-slate-400 flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          <span>Deadline: {formatDateTime(dep.booking_deadline)}</span>
                        </div>
                        {canBook ? (
                          isCustomer ? (
                            <button
                              type="button"
                              onClick={() => { setSelectedDeparture(dep.id); form.reset({ travellers: 1, notes: "" }); }}
                              className="mt-2 w-full py-2 bg-teal-600 hover:bg-teal-700 text-white font-medium rounded-lg text-xs transition-colors flex items-center justify-center gap-1.5"
                            >
                              <TicketCheck className="w-3.5 h-3.5" /> Book this tour
                            </button>
                          ) : (
                            <Link
                              to="/auth/login"
                              state={{ from: location }}
                              className="mt-2 w-full py-2 bg-teal-600 hover:bg-teal-700 text-white font-medium rounded-lg text-xs transition-colors flex items-center justify-center gap-1.5"
                            >
                              Sign in to book <ArrowRight className="w-3.5 h-3.5" />
                            </Link>
                          )
                        ) : (
                          <Badge tone="slate">{dep.status.replace(/_/g, " ")}</Badge>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </DataState>

            {selectedDeparture && isCustomer && (
              <form
                noValidate
                onSubmit={form.handleSubmit((values) => createBooking.mutate(values))}
                className="pt-4 border-t border-slate-100 space-y-3"
              >
                <h4 className="text-sm font-bold text-slate-900">Reserve your seats</h4>
                <label className="block text-xs font-medium text-slate-700">
                  Travellers
                  <input type="number" min={1} {...form.register("travellers", { valueAsNumber: true })} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
                  {form.formState.errors.travellers && (
                    <span className="block text-red-600 text-[11px]">{form.formState.errors.travellers.message}</span>
                  )}
                </label>
                <label className="block text-xs font-medium text-slate-700">
                  Notes (optional)
                  <textarea rows={2} {...form.register("notes")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
                </label>
                <button
                  type="submit"
                  disabled={createBooking.isPending}
                  className="w-full py-2 text-sm font-semibold bg-emerald-700 text-white rounded-lg disabled:opacity-60"
                >
                  {createBooking.isPending ? "Reserving seats..." : "Confirm booking"}
                </button>
                <SubmitError message={createBooking.isError ? createBooking.error.message : null} />
              </form>
            )}

            <div className="pt-4 border-t border-slate-100 text-center">
              <Link
                to={`/contact?package=${packageData.slug}`}
                className="text-xs text-teal-600 font-semibold hover:underline"
              >
                Need a private group date or custom package?
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
