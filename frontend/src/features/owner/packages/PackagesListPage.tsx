import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/api/client";
import { PackageListItem } from "@/types";
import { formatBDT } from "@/lib/money";
import {
  Package as PackageIcon,
  Plus,
  Compass,
  Edit,
  Eye,
  Archive,
  CheckCircle,
  AlertCircle,
} from "lucide-react";

export const PackagesListPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [statusFilter, setStatusFilter] = useState<string>("ALL");
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; text: string } | null>(null);

  const { data: packages, isLoading, isError, refetch } = useQuery<PackageListItem[]>({
    queryKey: ["owner-packages", statusFilter],
    queryFn: () => {
      const url =
        statusFilter === "ALL"
          ? "/api/v1/owner/packages"
          : `/api/v1/owner/packages?status=${statusFilter}`;
      return apiClient<PackageListItem[]>(url);
    },
  });

  const publishMutation = useMutation({
    mutationFn: (packageId: string) =>
      apiClient(`/api/v1/owner/packages/${packageId}/publish`, { method: "POST" }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["owner-packages"] });
      setFeedback({ type: "success", text: "Package successfully published!" });
      setTimeout(() => setFeedback(null), 4000);
    },
    onError: (err: unknown) => {
      const msg = err instanceof Error ? err.message : "Failed to publish package.";
      setFeedback({ type: "error", text: msg });
    },
  });

  const archiveMutation = useMutation({
    mutationFn: (packageId: string) =>
      apiClient(`/api/v1/owner/packages/${packageId}/archive`, { method: "POST" }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["owner-packages"] });
      setFeedback({ type: "success", text: "Package archived." });
      setTimeout(() => setFeedback(null), 4000);
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
            <PackageIcon className="w-6 h-6 text-teal-600" />
            Tour Packages
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Create, manage itineraries, upload photos, and publish domestic tour packages.
          </p>
        </div>

        <Link
          to="/owner/packages/new"
          className="inline-flex items-center gap-2 px-4 py-2 bg-teal-600 hover:bg-teal-700 text-white font-medium text-sm rounded-lg transition-colors shadow-sm self-start sm:self-auto"
        >
          <Plus className="w-4 h-4" />
          <span>New Tour Package</span>
        </Link>
      </div>

      {feedback && (
        <div
          className={`p-4 rounded-xl text-sm flex items-center gap-2 border ${
            feedback.type === "success"
              ? "bg-emerald-50 text-emerald-800 border-emerald-200"
              : "bg-red-50 text-red-800 border-red-200"
          }`}
        >
          {feedback.type === "success" ? (
            <CheckCircle className="w-5 h-5 text-emerald-600 shrink-0" />
          ) : (
            <AlertCircle className="w-5 h-5 text-red-600 shrink-0" />
          )}
          <span>{feedback.text}</span>
        </div>
      )}

      {/* Filter Tabs */}
      <div className="flex gap-2 border-b border-slate-200 pb-3 text-sm">
        {["ALL", "PUBLISHED", "DRAFT", "ARCHIVED"].map((tab) => (
          <button
            key={tab}
            onClick={() => setStatusFilter(tab)}
            className={`px-3 py-1.5 rounded-lg font-medium transition-colors ${
              statusFilter === tab
                ? "bg-slate-900 text-white"
                : "text-slate-600 hover:bg-slate-100"
            }`}
          >
            {tab.charAt(0) + tab.slice(1).toLowerCase()}
          </button>
        ))}
      </div>

      {/* Table List */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        {isLoading && (
          <div className="p-8 text-center text-sm text-slate-500">
            Loading tour packages...
          </div>
        )}

        {isError && (
          <div className="p-6 text-center text-sm text-red-600">
            Failed to load packages.{" "}
            <button onClick={() => refetch()} className="underline font-semibold">
              Retry
            </button>
          </div>
        )}

        {!isLoading && packages && packages.length === 0 && (
          <div className="p-12 text-center text-slate-500">
            <Compass className="w-12 h-12 text-slate-300 mx-auto mb-2" />
            <p className="font-semibold text-slate-700">No packages in this status</p>
            <p className="text-xs text-slate-400 mt-1">
              Create your first package to start scheduling departures.
            </p>
          </div>
        )}

        {!isLoading && packages && packages.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-sm">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-slate-600 text-xs font-semibold uppercase tracking-wider">
                  <th className="py-3 px-4">Package</th>
                  <th className="py-3 px-4">Destination</th>
                  <th className="py-3 px-4">Base Price (BDT)</th>
                  <th className="py-3 px-4">Duration</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-slate-700">
                {packages.map((pkg) => (
                  <tr key={pkg.id} className="hover:bg-slate-50/60 transition-colors">
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-3">
                        <div className="w-12 h-10 bg-slate-100 rounded-lg overflow-hidden shrink-0">
                          {pkg.cover_image_url ? (
                            <img
                              src={pkg.cover_image_url}
                              alt={pkg.title}
                              className="w-full h-full object-cover"
                            />
                          ) : (
                            <div className="w-full h-full flex items-center justify-center text-slate-300">
                              <PackageIcon className="w-5 h-5" />
                            </div>
                          )}
                        </div>
                        <div>
                          <p className="font-semibold text-slate-900 line-clamp-1">{pkg.title}</p>
                          <p className="text-xs text-slate-400 font-mono">/{pkg.slug}</p>
                        </div>
                      </div>
                    </td>
                    <td className="py-3 px-4 text-slate-600">{pkg.destination}</td>
                    <td className="py-3 px-4 font-mono font-medium text-slate-900">
                      {formatBDT(pkg.base_price)}
                    </td>
                    <td className="py-3 px-4 text-slate-500">
                      {pkg.duration_days} {pkg.duration_days === 1 ? "Day" : "Days"}
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={`inline-block px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                          pkg.status === "PUBLISHED"
                            ? "bg-emerald-100 text-emerald-800"
                            : pkg.status === "DRAFT"
                            ? "bg-amber-100 text-amber-800"
                            : "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {pkg.status}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right">
                      <div className="inline-flex items-center gap-2">
                        {pkg.status === "PUBLISHED" && (
                          <Link
                            to={`/tours/${pkg.slug}`}
                            target="_blank"
                            title="View Public Page"
                            className="p-1 text-slate-400 hover:text-teal-600 transition"
                          >
                            <Eye className="w-4 h-4" />
                          </Link>
                        )}
                        <Link
                          to={`/owner/packages/${pkg.id}`}
                          title="Edit Package"
                          className="p-1 text-slate-500 hover:text-slate-900 transition"
                        >
                          <Edit className="w-4 h-4" />
                        </Link>
                        {pkg.status === "DRAFT" && (
                          <button
                            onClick={() => publishMutation.mutate(pkg.id)}
                            title="Publish Package"
                            className="px-2 py-1 bg-emerald-600 hover:bg-emerald-700 text-white rounded text-xs font-medium transition"
                          >
                            Publish
                          </button>
                        )}
                        {pkg.status !== "ARCHIVED" && (
                          <button
                            onClick={() => archiveMutation.mutate(pkg.id)}
                            title="Archive"
                            className="p-1 text-slate-400 hover:text-red-500 transition"
                          >
                            <Archive className="w-4 h-4" />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
