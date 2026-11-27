import React, { useState } from "react";
import { useParams, Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/api/client";
import { Package, Departure } from "@/types";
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
} from "lucide-react";

export const PackageDetailPage: React.FC = () => {
  const { slug } = useParams<{ slug: string }>();
  const [selectedImage, setSelectedImage] = useState<string | null>(null);

  const { data: packageData, isLoading: pkgLoading, isError: pkgError } = useQuery<Package>({
    queryKey: ["package-detail", slug],
    queryFn: () => apiClient<Package>(`/api/v1/public/packages/${slug}`),
    enabled: !!slug,
  });

  const { data: departures, isLoading: depLoading } = useQuery<Departure[]>({
    queryKey: ["package-departures", slug],
    queryFn: () => apiClient<Departure[]>(`/api/v1/public/packages/${slug}/departures`),
    enabled: !!slug,
  });

  if (pkgLoading) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-16 text-center">
        <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-teal-600 mx-auto"></div>
        <p className="text-sm text-slate-500 mt-4">Loading tour package details...</p>
      </div>
    );
  }

  if (pkgError || !packageData) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-16 text-center">
        <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-3" />
        <h2 className="text-xl font-bold text-slate-900">Tour Package Not Found</h2>
        <p className="text-sm text-slate-500 mt-1 mb-6">
          The requested tour package is unavailable or has been archived.
        </p>
        <Link
          to="/tours"
          className="inline-flex items-center px-4 py-2 bg-teal-600 text-white font-medium rounded-lg text-sm"
        >
          Browse All Tours
        </Link>
      </div>
    );
  }

  const finalPrice = Math.max(0, Number(packageData.base_price) - Number(packageData.discount));
  const activeImage = selectedImage || packageData.cover_image_url || (packageData.images[0]?.url ?? null);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-12">
      {/* Title & Top Info */}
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
            <span className="text-3xl font-extrabold text-teal-700">{formatBDT(finalPrice)}</span>
            {Number(packageData.discount) > 0 && (
              <span className="text-sm text-slate-400 line-through">
                {formatBDT(packageData.base_price)}
              </span>
            )}
          </div>
          {packageData.advance_amount && (
            <p className="text-xs text-slate-500 mt-1">
              Advance required: <span className="font-semibold text-slate-700">{formatBDT(packageData.advance_amount)}</span>
            </p>
          )}
        </div>
      </div>

      {/* Gallery Section */}
      <div className="space-y-3">
        <div className="h-80 sm:h-[450px] bg-slate-100 rounded-2xl overflow-hidden shadow-sm relative">
          {activeImage ? (
            <img
              src={activeImage}
              alt={packageData.title}
              className="w-full h-full object-cover transition-all"
            />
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
                onClick={() => setSelectedImage(img.url)}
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

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-10">
        <div className="lg:col-span-2 space-y-10">
          {/* Overview */}
          {packageData.description && (
            <section className="space-y-3">
              <h2 className="text-xl font-bold text-slate-900">Trip Overview</h2>
              <div className="prose prose-slate max-w-none text-slate-600 text-sm leading-relaxed whitespace-pre-line">
                {packageData.description}
              </div>
            </section>
          )}

          {/* Itinerary */}
          <section className="space-y-4">
            <h2 className="text-xl font-bold text-slate-900 flex items-center gap-2">
              <Calendar className="w-5 h-5 text-teal-600" /> Day-by-Day Itinerary
            </h2>
            <div className="space-y-4 border-l-2 border-teal-200 pl-6 ml-3">
              {packageData.itinerary_days.map((day) => (
                <div key={day.day_number} className="relative space-y-1">
                  <div className="absolute -left-[31px] top-1.5 w-3 h-3 bg-teal-600 rounded-full border-2 border-white shadow-sm"></div>
                  <span className="text-xs font-bold uppercase tracking-wider text-teal-700 bg-teal-50 px-2 py-0.5 rounded">
                    Day {day.day_number}
                  </span>
                  <h3 className="font-bold text-slate-900 text-base">{day.title}</h3>
                  <p className="text-sm text-slate-600 leading-relaxed whitespace-pre-line">
                    {day.description}
                  </p>
                  {(day.accommodation || day.meals) && (
                    <div className="flex flex-wrap gap-4 pt-2 text-xs text-slate-500">
                      {day.accommodation && (
                        <span>
                          <strong className="text-slate-700">Stay:</strong> {day.accommodation}
                        </span>
                      )}
                      {day.meals && (
                        <span>
                          <strong className="text-slate-700">Meals:</strong> {day.meals}
                        </span>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </section>

          {/* Inclusions and Exclusions */}
          <section className="grid grid-cols-1 sm:grid-cols-2 gap-6 pt-4 border-t border-slate-200">
            <div className="space-y-3 bg-emerald-50/50 border border-emerald-100 p-5 rounded-2xl">
              <h3 className="font-bold text-slate-900 text-sm flex items-center gap-2 text-emerald-800">
                <Check className="w-4 h-4 text-emerald-600" /> Inclusions
              </h3>
              <ul className="space-y-2 text-xs text-slate-700">
                {packageData.inclusions.map((inc, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <Check className="w-3.5 h-3.5 text-emerald-600 shrink-0 mt-0.5" />
                    <span>{inc.item}</span>
                  </li>
                ))}
                {packageData.inclusions.length === 0 && (
                  <li className="text-slate-400">Standard transport and guided assistance.</li>
                )}
              </ul>
            </div>

            <div className="space-y-3 bg-rose-50/50 border border-rose-100 p-5 rounded-2xl">
              <h3 className="font-bold text-slate-900 text-sm flex items-center gap-2 text-rose-800">
                <X className="w-4 h-4 text-rose-600" /> Exclusions
              </h3>
              <ul className="space-y-2 text-xs text-slate-700">
                {packageData.exclusions.map((exc, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <X className="w-3.5 h-3.5 text-rose-600 shrink-0 mt-0.5" />
                    <span>{exc.item}</span>
                  </li>
                ))}
                {packageData.exclusions.length === 0 && (
                  <li className="text-slate-400">Personal tips and extra activities.</li>
                )}
              </ul>
            </div>
          </section>

          {/* Policies */}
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

        {/* Sidebar: Available Departures & Reservation Box */}
        <div className="space-y-6">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-6 sticky top-24">
            <div>
              <h3 className="font-bold text-slate-900 text-lg flex items-center gap-2">
                <Calendar className="w-5 h-5 text-teal-600" /> Guaranteed Departures
              </h3>
              <p className="text-xs text-slate-500 mt-1">
                Select an open departure date to initiate booking or submit a custom enquiry.
              </p>
            </div>

            {depLoading && (
              <div className="text-center py-6 text-xs text-slate-400">
                Checking live departures schedule...
              </div>
            )}

            {!depLoading && departures && departures.length === 0 && (
              <div className="p-4 bg-amber-50 rounded-xl text-amber-800 text-xs space-y-3">
                <p>No open departures scheduled right now.</p>
                <Link
                  to="/contact"
                  className="block text-center py-2 bg-amber-600 hover:bg-amber-700 text-white rounded-lg font-semibold"
                >
                  Request Custom Dates
                </Link>
              </div>
            )}

            {!depLoading && departures && departures.length > 0 && (
              <div className="space-y-3">
                {departures.map((dep) => (
                  <div
                    key={dep.id}
                    className="p-3.5 border border-slate-200 rounded-xl space-y-2 hover:border-teal-500 transition-colors"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-sm text-slate-900">
                        {formatDate(dep.departure_date)}
                      </span>
                      <span className="text-xs font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full">
                        {dep.available_seats} seats left
                      </span>
                    </div>

                    <div className="text-[11px] text-slate-500 flex items-center justify-between">
                      <span>Return: {formatDate(dep.return_date)}</span>
                      <span>
                        Price:{" "}
                        <strong className="text-slate-800">
                          {formatBDT(dep.price_override ? dep.price_override : finalPrice)}
                        </strong>
                      </span>
                    </div>

                    <div className="text-[10px] text-slate-400 flex items-center gap-1">
                      <Clock className="w-3 h-3" />
                      <span>Deadline: {formatDateTime(dep.booking_deadline)}</span>
                    </div>

                    <Link
                      to={`/contact?package=${packageData.slug}&departure=${dep.id}`}
                      className="mt-2 w-full py-2 bg-teal-600 hover:bg-teal-700 text-white font-medium rounded-lg text-xs transition-colors flex items-center justify-center gap-1.5"
                    >
                      <span>Enquire / Book This Date</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </Link>
                  </div>
                ))}
              </div>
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
