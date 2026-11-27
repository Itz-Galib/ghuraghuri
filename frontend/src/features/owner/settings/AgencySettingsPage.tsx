import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import * as z from "zod";
import { apiClient } from "@/api/client";
import { AgencySettings } from "@/types";
import { CheckCircle2, AlertCircle, Building, Save } from "lucide-react";

const settingsSchema = z.object({
  agency_name: z.string().min(1, "Agency name is required"),
  email: z.string().email("Invalid email").or(z.literal("")),
  phone: z.string().optional().or(z.literal("")),
  address: z.string().optional().or(z.literal("")),
  logo_url: z.string().optional().or(z.literal("")),
  default_currency: z.string().min(1, "Default currency is required"),
  payment_instructions: z.string().optional().or(z.literal("")),
});

type SettingsFormData = z.infer<typeof settingsSchema>;

export const AgencySettingsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: settings, isLoading, isError } = useQuery<AgencySettings>({
    queryKey: ["agency-settings"],
    queryFn: () => apiClient<AgencySettings>("/api/v1/owner/settings"),
  });

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<SettingsFormData>({
    resolver: zodResolver(settingsSchema),
    values: settings
      ? {
          agency_name: settings.agency_name,
          email: settings.email || "",
          phone: settings.phone || "",
          address: settings.address || "",
          logo_url: settings.logo_url || "",
          default_currency: settings.default_currency || "BDT",
          payment_instructions: settings.payment_instructions || "",
        }
      : undefined,
  });

  const mutation = useMutation({
    mutationFn: (payload: SettingsFormData) =>
      apiClient<AgencySettings>("/api/v1/owner/settings", {
        method: "PUT",
        body: JSON.stringify(payload),
      }),
    onSuccess: (updated) => {
      queryClient.setQueryData(["agency-settings"], updated);
      setSuccessMsg("Agency settings saved successfully.");
      setErrorMsg(null);
      setTimeout(() => setSuccessMsg(null), 4000);
    },
    onError: (err: unknown) => {
      const msg = err instanceof Error ? err.message : "Failed to update settings.";
      setErrorMsg(msg);
      setSuccessMsg(null);
    },
  });

  const onSubmit = async (data: SettingsFormData) => {
    await mutation.mutateAsync(data);
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-24">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-teal-600"></div>
      </div>
    );
  }

  if (isError) {
    return (
      <div className="p-4 bg-red-50 text-red-700 rounded-lg flex items-center gap-2">
        <AlertCircle className="w-5 h-5 shrink-0" />
        <span>Failed to load agency settings. Please refresh the page.</span>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
            <Building className="w-6 h-6 text-teal-600" />
            Agency Settings
          </h2>
          <p className="text-sm text-slate-500 mt-1">
            Manage your agency branding, contact information, and customer payment details.
          </p>
        </div>
      </div>

      {successMsg && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl text-sm flex items-center gap-2">
          <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {errorMsg && (
        <div className="p-4 bg-red-50 border border-red-200 text-red-800 rounded-xl text-sm flex items-center gap-2">
          <AlertCircle className="w-5 h-5 text-red-600 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      <form
        onSubmit={handleSubmit(onSubmit)}
        className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 sm:p-8 space-y-6"
      >
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <label className="block text-sm font-semibold text-slate-800 mb-1">
              Agency Name *
            </label>
            <input
              type="text"
              {...register("agency_name")}
              disabled={isSubmitting}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-teal-500 focus:border-teal-500 outline-none"
            />
            {errors.agency_name && (
              <p className="text-xs text-red-600 mt-1">{errors.agency_name.message}</p>
            )}
          </div>

          <div>
            <label className="block text-sm font-semibold text-slate-800 mb-1">
              Default Currency
            </label>
            <input
              type="text"
              {...register("default_currency")}
              readOnly
              className="w-full px-3 py-2 border border-slate-200 bg-slate-50 text-slate-600 rounded-lg text-sm cursor-not-allowed font-mono"
            />
            <p className="text-xs text-slate-400 mt-1">
              Fixed to Bangladeshi Taka (BDT) per platform specification.
            </p>
          </div>

          <div>
            <label className="block text-sm font-semibold text-slate-800 mb-1">
              Contact Email
            </label>
            <input
              type="email"
              {...register("email")}
              disabled={isSubmitting}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-teal-500 focus:border-teal-500 outline-none"
            />
            {errors.email && (
              <p className="text-xs text-red-600 mt-1">{errors.email.message}</p>
            )}
          </div>

          <div>
            <label className="block text-sm font-semibold text-slate-800 mb-1">
              Contact Phone
            </label>
            <input
              type="text"
              {...register("phone")}
              disabled={isSubmitting}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-teal-500 focus:border-teal-500 outline-none"
              placeholder="+880 1700-000000"
            />
          </div>

          <div className="md:col-span-2">
            <label className="block text-sm font-semibold text-slate-800 mb-1">
              Office Address
            </label>
            <input
              type="text"
              {...register("address")}
              disabled={isSubmitting}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-teal-500 focus:border-teal-500 outline-none"
              placeholder="e.g. House 12, Road 4, Dhanmondi, Dhaka"
            />
          </div>

          <div className="md:col-span-2">
            <label className="block text-sm font-semibold text-slate-800 mb-1">
              Agency Logo URL
            </label>
            <input
              type="url"
              {...register("logo_url")}
              disabled={isSubmitting}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-teal-500 focus:border-teal-500 outline-none"
              placeholder="https://example.com/logo.png"
            />
          </div>

          <div className="md:col-span-2">
            <label className="block text-sm font-semibold text-slate-800 mb-1">
              Customer Payment Instructions *
            </label>
            <textarea
              rows={4}
              {...register("payment_instructions")}
              disabled={isSubmitting}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-teal-500 focus:border-teal-500 outline-none"
              placeholder="Provide your bKash / Nagad merchant or personal numbers and bank account transfer details for customers..."
            />
            <p className="text-xs text-slate-500 mt-1">
              These instructions will be displayed to customers when submitting manual booking advance payments.
            </p>
          </div>
        </div>

        <div className="pt-4 border-t border-slate-100 flex justify-end">
          <button
            type="submit"
            disabled={isSubmitting}
            className="inline-flex items-center gap-2 px-6 py-2.5 bg-teal-600 hover:bg-teal-700 text-white font-medium text-sm rounded-lg transition-colors shadow-sm disabled:opacity-50"
          >
            <Save className="w-4 h-4" />
            {isSubmitting ? "Saving..." : "Save Settings"}
          </button>
        </div>
      </form>
    </div>
  );
};
