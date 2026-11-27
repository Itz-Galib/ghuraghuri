import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/api/client";
import type { PackageListPage } from "@/types/domain";
import { formatBDT } from "@/lib/money";
import { formatDate } from "@/lib/dates";
import {
  Compass,
  Search,
  MapPin,
  Calendar,
  ArrowRight,
  AlertCircle,
  SlidersHorizontal,
  ChevronLeft,
  ChevronRight,
  Sparkles,
} from "lucide-react";

type SortOption = "newest" | "oldest" | "price_low_high" | "price_high_low" | "departing_soonest";

const PAGE_SIZE = 12;

const SORT_OPTIONS: Array<{ value: SortOption; label: string }> = [
  { value: "newest", label: "Newest" },
  { value: "oldest", label: "Oldest" },
  { value: "price_low_high", label: "Price: low to high" },
  { value: "price_high_low", label: "Price: high to low" },
  { value: "departing_soonest", label: "Departing soonest" },
];

const inputClass =
  "w-full px-3 py-2 border border-slate-200 rounded-lg text-sm outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500";

export const ExploreToursPage: React.FC = () => {
  const [search, setSearch] = useState("");
  const [destination, setDestination] = useState("");
  const [category, setCategory] = useState("");
  const [minDuration, setMinDuration] = useState("");
  const [maxDuration, setMaxDuration] = useState("");
  const [minPrice, setMinPrice] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [sort, setSort] = useState<SortOption>("newest");
  const [page, setPage] = useState(0);

  const changeFilter = (update: () => void) => {
    update();
    setPage(0);
  };

  const { data, isLoading, isError, error, refetch, isFetching } = useQuery<PackageListPage>({
    queryKey: [
      "public-packages",
      search,
      destination,
      category,
      minDuration,
      maxDuration,
      minPrice,
      maxPrice,
      sort,
      page,
    ],
    queryFn: () => {
      const params = new URLSearchParams();
      if (search) params.append("search", search);
      if (destination) params.append("destination", destination);
      if (category) params.append("category", category);
      if (minDuration) params.append("min_duration_days", minDuration);
      if (maxDuration) params.append("max_duration_days", maxDuration);
      if (minPrice) params.append("min_price", minPrice);
      if (maxPrice) params.append("max_price", maxPrice);
      params.append("sort", sort);
      params.append("limit", String(PAGE_SIZE));
      params.append("offset", String(page * PAGE_SIZE));
      return apiClient<PackageListPage>(`/api/v1/public/packages?${params.toString()}`);
    },
  });

  const packages = data?.items ?? [];
  const total = data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const errorMessage = error instanceof Error ? error.message : "Failed to load tour packages.";

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <div className="space-y-4">
        <div>
          <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">
            Explore Tour Packages
          </h1>
          <p className="text-slate-600 text-sm mt-1">
            Carefully curated group adventures with guaranteed departures and transparent pricing.
          </p>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm space-y-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="relative flex-1">
              <label className="sr-only" htmlFor="tour-search">
                Search tours
              </label>
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                id="tour-search"
                type="text"
                placeholder="Search by tour title, activities..."
                value={search}
                onChange={(e) => changeFilter(() => setSearch(e.target.value))}
                className={`${inputClass} pl-9`}
              />
            </div>
            <div className="relative sm:w-64">
              <label className="sr-only" htmlFor="tour-destination">
                Destination
              </label>
              <MapPin className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                id="tour-destination"
                type="text"
                placeholder="Destination (e.g. Sajek, Cox's Bazar)"
                value={destination}
                onChange={(e) => changeFilter(() => setDestination(e.target.value))}
                className={`${inputClass} pl-9`}
              />
            </div>
          </div>

          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 border-t border-slate-100 pt-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1" htmlFor="tour-category">
                Category
              </label>
              <input
                id="tour-category"
                type="text"
                placeholder="BEACH, HILLS..."
                value={category}
                onChange={(e) => changeFilter(() => setCategory(e.target.value))}
                className={inputClass}
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1" htmlFor="tour-min-duration">
                Min days
              </label>
              <input
                id="tour-min-duration"
                type="number"
                min={1}
                placeholder="Any"
                value={minDuration}
                onChange={(e) => changeFilter(() => setMinDuration(e.target.value))}
                className={inputClass}
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1" htmlFor="tour-max-duration">
                Max days
              </label>
              <input
                id="tour-max-duration"
                type="number"
                min={1}
                placeholder="Any"
                value={maxDuration}
                onChange={(e) => changeFilter(() => setMaxDuration(e.target.value))}
                className={inputClass}
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1" htmlFor="tour-sort">
                Sort by
              </label>
              <select
                id="tour-sort"
                value={sort}
                onChange={(e) => changeFilter(() => setSort(e.target.value as SortOption))}
                className={inputClass}
              >
                {SORT_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1" htmlFor="tour-min-price">
                Min price (BDT)
              </label>
              <input
                id="tour-min-price"
                type="number"
                min={0}
                step="0.01"
                placeholder="Any"
                value={minPrice}
                onChange={(e) => changeFilter(() => setMinPrice(e.target.value))}
                className={inputClass}
              />
            </div>
            <div className="lg:col-span-3">
              <label className="block text-xs font-semibold text-slate-600 mb-1" htmlFor="tour-max-price">
                Max price (BDT)
              </label>
              <input
                id="tour-max-price"
                type="number"
                min={0}
                step="0.01"
                placeholder="Any"
                value={maxPrice}
                onChange={(e) => changeFilter(() => setMaxPrice(e.target.value))}
                className={inputClass}
              />
            </div>
          </div>

          <div className="flex items-center justify-between text-xs text-slate-500">
            <span className="flex items-center gap-1">
              <SlidersHorizontal className="w-3.5 h-3.5" />
              {isFetching ? "Updating results..." : `${total} package(s) found`}
            </span>
            {(search || destination || category || minDuration || maxDuration || minPrice || maxPrice) && (
              <button
                type="button"
                onClick={() =>
                  changeFilter(() => {
                    setSearch("");
                    setDestination("");
                    setCategory("");
                    setMinDuration("");
                    setMaxDuration("");
                    setMinPrice("");
                    setMaxPrice("");
                  })
                }
                className="font-semibold text-teal-700 hover:underline"
              >
                Clear filters
              </button>
            )}
          </div>
        </div>
      </div>

      {isLoading && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6" aria-busy="true">
          {[1, 2, 3].map((i) => (
            <div key={i} className="bg-white rounded-2xl border border-slate-200 p-4 space-y-3 animate-pulse">
              <div className="h-48 bg-slate-100 rounded-xl" />
              <div className="h-4 bg-slate-100 rounded w-3/4" />
              <div className="h-3 bg-slate-100 rounded w-1/2" />
            </div>
          ))}
        </div>
      )}

      {isError && (
        <div className="p-4 bg-red-50 border border-red-200 text-red-700 rounded-xl text-sm flex items-center justify-between" role="alert">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-5 h-5" />
            <span>{errorMessage}</span>
          </div>
          <button onClick={() => refetch()} className="font-semibold underline">
            Try Again
          </button>
        </div>
      )}

      {!isLoading && !isError && packages.length === 0 && (
        <div className="text-center py-16 bg-white rounded-2xl border border-slate-200 p-8">
          <Compass className="w-12 h-12 text-slate-300 mx-auto mb-3" />
          <h3 className="text-lg font-bold text-slate-800">No tour packages found</h3>
          <p className="text-sm text-slate-500 max-w-sm mx-auto mt-1">
            Try adjusting your search criteria or explore other destinations.
          </p>
        </div>
      )}

      {!isLoading && !isError && packages.length > 0 && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {packages.map((pkg) => (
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
                  {pkg.is_new && (
                    <span className="absolute top-3 right-3 bg-teal-600 text-white px-2.5 py-1 rounded-full text-xs font-bold shadow-sm flex items-center gap-1">
                      <Sparkles className="w-3 h-3" /> New
                    </span>
                  )}
                </div>

                <div className="p-5 space-y-3">
                  <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs font-medium text-slate-500">
                    <span className="flex items-center gap-1">
                      <Calendar className="w-3.5 h-3.5 text-slate-400" />
                      {pkg.duration_days} {pkg.duration_days === 1 ? "Day" : "Days"} Itinerary
                    </span>
                    {pkg.category && (
                      <span className="px-2 py-0.5 rounded-full bg-slate-100 text-slate-600">
                        {pkg.category}
                      </span>
                    )}
                    {pkg.next_departure_date && (
                      <span>Departs {formatDate(pkg.next_departure_date)}</span>
                    )}
                  </div>

                  <h3 className="font-bold text-slate-900 text-lg leading-snug line-clamp-2">
                    {pkg.title}
                  </h3>

                  <div className="pt-2 flex items-baseline gap-2">
                    <span className="text-xl font-extrabold text-teal-700">
                      {formatBDT(pkg.final_price)}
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
          ))}
        </div>
      )}

      {!isLoading && !isError && totalPages > 1 && (
        <nav className="flex items-center justify-center gap-4" aria-label="Tour pagination">
          <button
            type="button"
            onClick={() => setPage((current) => Math.max(0, current - 1))}
            disabled={page === 0}
            className="inline-flex items-center gap-1 px-3 py-2 rounded-lg border border-slate-200 text-sm font-medium text-slate-700 disabled:opacity-40"
          >
            <ChevronLeft className="w-4 h-4" /> Previous
          </button>
          <span className="text-sm text-slate-600">
            Page {page + 1} of {totalPages}
          </span>
          <button
            type="button"
            onClick={() => setPage((current) => Math.min(totalPages - 1, current + 1))}
            disabled={page >= totalPages - 1}
            className="inline-flex items-center gap-1 px-3 py-2 rounded-lg border border-slate-200 text-sm font-medium text-slate-700 disabled:opacity-40"
          >
            Next <ChevronRight className="w-4 h-4" />
          </button>
        </nav>
      )}
    </div>
  );
};
