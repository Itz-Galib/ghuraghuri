import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/api/client";
import type { PackageListItem } from "@/types/domain";
import { formatBDT } from "@/lib/money";
import { Compass, Search, MapPin, Calendar, ArrowRight, AlertCircle } from "lucide-react";

export const ExploreToursPage: React.FC = () => {
  const [search, setSearch] = useState("");
  const [destination, setDestination] = useState("");

  const { data: packages, isLoading, isError, refetch } = useQuery<PackageListItem[]>({
    queryKey: ["public-packages", search, destination],
    queryFn: () => {
      const params = new URLSearchParams();
      if (search) params.append("search", search);
      if (destination) params.append("destination", destination);
      return apiClient<PackageListItem[]>(`/api/v1/public/packages?${params.toString()}`);
    },
  });

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      {/* Header & Filter Controls */}
      <div className="space-y-4">
        <div>
          <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">
            Explore Tour Packages
          </h1>
          <p className="text-slate-600 text-sm mt-1">
            Carefully curated group adventures with guaranteed departures and transparent pricing.
          </p>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col sm:flex-row gap-4">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
            <input
              type="text"
              placeholder="Search by tour title, activities..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-4 py-2 border border-slate-200 rounded-lg text-sm outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500"
            />
          </div>
          <div className="relative sm:w-64">
            <MapPin className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
            <input
              type="text"
              placeholder="Destination (e.g. Sajek, Cox's Bazar)"
              value={destination}
              onChange={(e) => setDestination(e.target.value)}
              className="w-full pl-9 pr-4 py-2 border border-slate-200 rounded-lg text-sm outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500"
            />
          </div>
        </div>
      </div>

      {/* Loading state */}
      {isLoading && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {[1, 2, 3].map((i) => (
            <div key={i} className="bg-white rounded-2xl border border-slate-200 p-4 space-y-3 animate-pulse">
              <div className="h-48 bg-slate-100 rounded-xl"></div>
              <div className="h-4 bg-slate-100 rounded w-3/4"></div>
              <div className="h-3 bg-slate-100 rounded w-1/2"></div>
            </div>
          ))}
        </div>
      )}

      {/* Error state */}
      {isError && (
        <div className="p-4 bg-red-50 border border-red-200 text-red-700 rounded-xl text-sm flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-5 h-5" />
            <span>Failed to load tour packages.</span>
          </div>
          <button onClick={() => refetch()} className="font-semibold underline">
            Try Again
          </button>
        </div>
      )}

      {/* Empty state */}
      {!isLoading && !isError && packages && packages.length === 0 && (
        <div className="text-center py-16 bg-white rounded-2xl border border-slate-200 p-8">
          <Compass className="w-12 h-12 text-slate-300 mx-auto mb-3" />
          <h3 className="text-lg font-bold text-slate-800">No tour packages found</h3>
          <p className="text-sm text-slate-500 max-w-sm mx-auto mt-1">
            Try adjusting your search criteria or explore other destinations.
          </p>
        </div>
      )}

      {/* Package Cards Grid */}
      {!isLoading && packages && packages.length > 0 && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {packages.map((pkg) => {
            // Price comes from the server; the client never performs money arithmetic.
            const finalPrice = pkg.final_price;
            return (
              <div
                key={pkg.id}
                className="bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm hover:shadow-md transition-shadow flex flex-col justify-between"
              >
                <div>
                  <div className="relative h-48 bg-slate-100 overflow-hidden">
                    {pkg.cover_image_url ? (
                      <img
                        src={pkg.cover_image_url}
                        alt={pkg.title}
                        className="w-full h-full object-cover"
                      />
                    ) : (
                      <div className="w-full h-full flex items-center justify-center text-slate-400 bg-slate-100">
                        <Compass className="w-10 h-10 text-slate-300" />
                      </div>
                    )}
                    <div className="absolute top-3 left-3 bg-white/90 backdrop-blur-sm px-2.5 py-1 rounded-full text-xs font-semibold text-slate-700 flex items-center gap-1 shadow-sm">
                      <MapPin className="w-3 h-3 text-teal-600" />
                      <span>{pkg.destination}</span>
                    </div>
                  </div>

                  <div className="p-5 space-y-3">
                    <div className="flex items-center gap-2 text-xs font-medium text-slate-500">
                      <Calendar className="w-3.5 h-3.5 text-slate-400" />
                      <span>
                        {pkg.duration_days} {pkg.duration_days === 1 ? "Day" : "Days"} Itinerary
                      </span>
                    </div>

                    <h3 className="font-bold text-slate-900 text-lg leading-snug line-clamp-2">
                      {pkg.title}
                    </h3>

                    <div className="pt-2 flex items-baseline gap-2">
                      <span className="text-xl font-extrabold text-teal-700">
                        {formatBDT(finalPrice)}
                      </span>
                      {pkg.discount > 0 && (
                        <span className="text-xs text-slate-400 line-through">
                          {formatBDT(pkg.base_price)}
                        </span>
                      )}
                      <span className="text-xs text-slate-500 font-normal">/ traveller</span>
                    </div>
                  </div>
                </div>

                <div className="p-5 pt-0">
                  <Link
                    to={`/tours/${pkg.slug}`}
                    className="w-full py-2.5 px-4 bg-slate-900 hover:bg-teal-600 text-white font-medium rounded-xl text-sm transition-colors flex items-center justify-center gap-2"
                  >
                    <span>View Tour Details</span>
                    <ArrowRight className="w-4 h-4" />
                  </Link>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
