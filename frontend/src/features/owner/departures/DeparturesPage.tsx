import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import * as z from "zod";
import { apiClient } from "@/api/client";
import { Departure, DepartureStatus, PackageListItem } from "@/types";
import { formatBDT } from "@/lib/money";
import { formatDate } from "@/lib/dates";
import {
  CalendarDays,
  Plus,
  CheckCircle2,
  AlertCircle,
  X,
} from "lucide-react";

const departureSchema = z.object({
  package_id: z.string().min(1, "Please select a tour package"),
  departure_date: z.string().min(1, "Departure date is required"),
  return_date: z.string().min(1, "Return date is required"),
  booking_deadline: z.string().min(1, "Booking deadline is required"),
  capacity: z.coerce.number().min(1, "Capacity must be at least 1"),
  price_override: z.coerce.number().optional().nullable(),
});

type DepartureFormData = z.infer<typeof departureSchema>;

export const DeparturesPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; text: string } | null>(null);

  // Fetch all departures
  const { data: departures, isLoading, isError } = useQuery<Departure[]>({
    queryKey: ["owner-departures"],
    queryFn: () => apiClient<Departure[]>("/api/v1/owner/departures"),
  });

  // Fetch packages for dropdown
  const { data: packages } = useQuery<PackageListItem[]>({
    queryKey: ["owner-packages-select"],
    queryFn: () => apiClient<PackageListItem[]>("/api/v1/owner/packages"),
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<DepartureFormData>({
    resolver: zodResolver(departureSchema),
    defaultValues: {
      capacity: 20,
    },
  });

  const createMutation = useMutation({
    mutationFn: (data: DepartureFormData) =>
      apiClient<Departure>("/api/v1/owner/departures", {
        method: "POST",
        body: JSON.stringify(data),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["owner-departures"] });
      setFeedback({ type: "success", text: "Departure successfully scheduled!" });
      setIsModalOpen(false);
      reset();
      setTimeout(() => setFeedback(null), 4000);
    },
    onError: (err: unknown) => {
      const msg = err instanceof Error ? err.message : "Failed to create departure.";
      setFeedback({ type: "error", text: msg });
    },
  });

  const statusMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: DepartureStatus }) =>
      apiClient<Departure>(`/api/v1/owner/departures/${id}/status`, {
        method: "POST",
        body: JSON.stringify({ status }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["owner-departures"] });
      setFeedback({ type: "success", text: "Departure status updated." });
      setTimeout(() => setFeedback(null), 4000);
    },
  });

  const onSubmit = async (data: DepartureFormData) => {
    await createMutation.mutateAsync(data);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
            <CalendarDays className="w-6 h-6 text-teal-600" />
            Departures & Seats
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Schedule departure dates, set capacity limits, and monitor live seat reservations.
          </p>
        </div>

        <button
          onClick={() => setIsModalOpen(true)}
          className="inline-flex items-center gap-2 px-4 py-2 bg-teal-600 hover:bg-teal-700 text-white font-medium text-sm rounded-lg transition shadow-sm self-start sm:self-auto"
        >
          <Plus className="w-4 h-4" />
          <span>Schedule Departure</span>
        </button>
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
            <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0" />
          ) : (
            <AlertCircle className="w-5 h-5 text-red-600 shrink-0" />
          )}
          <span>{feedback.text}</span>
        </div>
      )}

      {/* Departures Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        {isLoading && (
          <div className="p-8 text-center text-sm text-slate-500">
            Loading scheduled departures...
          </div>
        )}

        {isError && (
          <div className="p-6 text-center text-sm text-red-600">
            Failed to load departures.
          </div>
        )}

        {!isLoading && departures && departures.length === 0 && (
          <div className="p-12 text-center text-slate-500">
            <CalendarDays className="w-12 h-12 text-slate-300 mx-auto mb-2" />
            <p className="font-semibold text-slate-700">No scheduled departures yet</p>
            <p className="text-xs text-slate-400 mt-1">
              Click Schedule Departure to add upcoming trip dates.
            </p>
          </div>
        )}

        {!isLoading && departures && departures.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-sm">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-slate-600 text-xs font-semibold uppercase tracking-wider">
                  <th className="py-3 px-4">Tour Package</th>
                  <th className="py-3 px-4">Departure Date</th>
                  <th className="py-3 px-4">Return Date</th>
                  <th className="py-3 px-4">Capacity / Booked</th>
                  <th className="py-3 px-4">Price Override</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-slate-700">
                {departures.map((dep) => {
                  const percent = Math.min(100, Math.round((dep.seats_booked / dep.capacity) * 100));
                  return (
                    <tr key={dep.id} className="hover:bg-slate-50/60 transition-colors">
                      <td className="py-3 px-4 font-semibold text-slate-900">
                        {dep.package_title || "Tour Package"}
                      </td>
                      <td className="py-3 px-4">{formatDate(dep.departure_date)}</td>
                      <td className="py-3 px-4">{formatDate(dep.return_date)}</td>
                      <td className="py-3 px-4">
                        <div className="space-y-1">
                          <div className="flex items-center justify-between text-xs font-medium">
                            <span>
                              {dep.seats_booked} / {dep.capacity} booked
                            </span>
                            <span className="text-emerald-700 font-semibold">
                              {dep.available_seats} left
                            </span>
                          </div>
                          <div className="w-36 h-2 bg-slate-100 rounded-full overflow-hidden">
                            <div
                              className="h-full bg-teal-500 rounded-full"
                              style={{ width: `${percent}%` }}
                            ></div>
                          </div>
                        </div>
                      </td>
                      <td className="py-3 px-4 font-mono text-xs">
                        {dep.price_override ? formatBDT(dep.price_override) : "Standard"}
                      </td>
                      <td className="py-3 px-4">
                        <span
                          className={`inline-block px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                            dep.status === "OPEN"
                              ? "bg-emerald-100 text-emerald-800"
                              : dep.status === "CLOSED"
                              ? "bg-slate-100 text-slate-700"
                              : "bg-rose-100 text-rose-800"
                          }`}
                        >
                          {dep.status}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-right">
                        <div className="inline-flex items-center gap-1.5 text-xs">
                          {dep.status === "OPEN" && (
                            <button
                              onClick={() =>
                                statusMutation.mutate({ id: dep.id, status: "CLOSED" })
                              }
                              className="px-2 py-1 text-slate-600 hover:bg-slate-100 rounded"
                            >
                              Close
                            </button>
                          )}
                          {dep.status === "CLOSED" && (
                            <button
                              onClick={() =>
                                statusMutation.mutate({ id: dep.id, status: "OPEN" })
                              }
                              className="px-2 py-1 text-emerald-700 hover:bg-emerald-50 rounded font-medium"
                            >
                              Re-open
                            </button>
                          )}
                          {dep.status !== "CANCELLED" && (
                            <button
                              onClick={() =>
                                statusMutation.mutate({ id: dep.id, status: "CANCELLED" })
                              }
                              className="px-2 py-1 text-rose-600 hover:bg-rose-50 rounded"
                            >
                              Cancel
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Schedule Departure Modal */}
      {isModalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-xl border border-slate-200 max-w-lg w-full p-6 space-y-6">
            <div className="flex items-center justify-between border-b pb-3">
              <h3 className="font-bold text-slate-900 text-lg">Schedule Departure</h3>
              <button
                onClick={() => setIsModalOpen(false)}
                className="text-slate-400 hover:text-slate-600 p-1"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Tour Package *
                </label>
                <select
                  {...register("package_id")}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-1 focus:ring-teal-500"
                >
                  <option value="">Select a package</option>
                  {packages?.map((pkg) => (
                    <option key={pkg.id} value={pkg.id}>
                      {pkg.title} ({pkg.destination})
                    </option>
                  ))}
                </select>
                {errors.package_id && (
                  <p className="text-xs text-red-600 mt-1">{errors.package_id.message}</p>
                )}
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Departure Date *
                  </label>
                  <input
                    type="date"
                    {...register("departure_date")}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm outline-none"
                  />
                  {errors.departure_date && (
                    <p className="text-xs text-red-600 mt-1">{errors.departure_date.message}</p>
                  )}
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Return Date *
                  </label>
                  <input
                    type="date"
                    {...register("return_date")}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm outline-none"
                  />
                  {errors.return_date && (
                    <p className="text-xs text-red-600 mt-1">{errors.return_date.message}</p>
                  )}
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Booking Deadline (Date & Time) *
                </label>
                <input
                  type="datetime-local"
                  {...register("booking_deadline")}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm outline-none"
                />
                {errors.booking_deadline && (
                  <p className="text-xs text-red-600 mt-1">{errors.booking_deadline.message}</p>
                )}
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Capacity (Seats) *
                  </label>
                  <input
                    type="number"
                    {...register("capacity")}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm outline-none font-mono"
                  />
                  {errors.capacity && (
                    <p className="text-xs text-red-600 mt-1">{errors.capacity.message}</p>
                  )}
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Price Override (BDT)
                  </label>
                  <input
                    type="number"
                    step="0.01"
                    {...register("price_override")}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm outline-none font-mono"
                    placeholder="Leave empty for base price"
                  />
                </div>
              </div>

              <div className="pt-3 border-t flex justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setIsModalOpen(false)}
                  className="px-4 py-2 border border-slate-200 text-slate-600 text-sm font-medium rounded-lg hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSubmitting || createMutation.isPending}
                  className="px-4 py-2 bg-teal-600 hover:bg-teal-700 text-white text-sm font-semibold rounded-lg shadow-sm disabled:opacity-50"
                >
                  {isSubmitting || createMutation.isPending ? "Scheduling..." : "Confirm Schedule"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
