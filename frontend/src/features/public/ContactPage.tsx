import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { Mail, Phone, MapPin, CheckCircle2 } from "lucide-react";
import { apiClient } from "@/api/client";
import { DataState, SubmitError } from "@/components/ui";
import { formatBDT } from "@/lib/money";
import type { AgencySettings, Enquiry, PackageDetail as PackageDetailData } from "@/types/domain";

const enquirySchema = z.object({
  customer_name: z.string().min(2, "Please enter your name"),
  phone: z.string().min(8, "Please enter a valid phone number"),
  email: z.union([z.string().email("Enter a valid email address"), z.literal("")]),
  travellers: z.coerce.number().int().min(1, "At least one traveller"),
  package_id: z.string().optional(),
  departure_id: z.string().optional(),
  preferred_date: z.string().optional(),
  notes: z.string().optional(),
});
type EnquiryValues = z.infer<typeof enquirySchema>;

export const ContactPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const packageSlug = searchParams.get("package") || "";
  const departureParam = searchParams.get("departure") || "";
  const [submitted, setSubmitted] = useState<Enquiry | null>(null);
  const queryClient = useQueryClient();

  const agencyQuery = useQuery<AgencySettings>({
    queryKey: ["public", "agency"],
    queryFn: () => apiClient<AgencySettings>("/api/v1/public/agency/info"),
  });

  const packageQuery = useQuery<PackageDetailData>({
    queryKey: ["package-detail", packageSlug],
    queryFn: () => apiClient<PackageDetailData>(`/api/v1/public/packages/${packageSlug}`),
    enabled: !!packageSlug,
  });

  const form = useForm<EnquiryValues>({
    resolver: zodResolver(enquirySchema),
    defaultValues: {
      customer_name: "",
      phone: "",
      email: "",
      travellers: 1,
      package_id: "",
      departure_id: departureParam,
      preferred_date: "",
      notes: "",
    },
  });

  useEffect(() => {
    if (packageQuery.data) {
      form.setValue("package_id", packageQuery.data.id);
    }
  }, [packageQuery.data, form]);

  const submit = useMutation({
    mutationFn: (values: EnquiryValues) =>
      apiClient<Enquiry>("/api/v1/public/enquiries", {
        method: "POST",
        body: JSON.stringify({
          customer_name: values.customer_name,
          phone: values.phone,
          email: values.email || null,
          travellers: Number(values.travellers),
          package_id: values.package_id || null,
          departure_id: values.departure_id || null,
          preferred_date: values.preferred_date ? new Date(values.preferred_date).toISOString() : null,
          notes: values.notes?.trim() || null,
        }),
      }),
    onSuccess: (enquiry) => {
      setSubmitted(enquiry);
      form.reset({
        customer_name: "",
        phone: "",
        email: "",
        travellers: 1,
        package_id: packageQuery.data?.id ?? "",
        departure_id: "",
        preferred_date: "",
        notes: "",
      });
      void queryClient.invalidateQueries({ queryKey: ["owner", "enquiries"] });
    },
  });

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-6">
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-8">
        <h1 className="text-2xl font-bold text-slate-900 mb-2">Contact & Travel Enquiry</h1>
        <p className="text-sm text-slate-600 mb-8">
          Send your trip details directly to the travel desk. We will follow up with a quotation.
        </p>

        <DataState
          isLoading={agencyQuery.isLoading}
          isError={agencyQuery.isError}
          error={agencyQuery.error}
          data={agencyQuery.data}
          emptyTitle="Agency contact details unavailable"
          onRetry={() => void agencyQuery.refetch()}
        >
          {(agency) => (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8 pb-8 border-b border-slate-100">
              <div className="flex items-start gap-3">
                <Phone className="w-5 h-5 text-teal-600 shrink-0 mt-0.5" />
                <div>
                  <p className="text-xs font-semibold text-slate-500 uppercase">Call or SMS</p>
                  <p className="text-sm font-medium text-slate-900">{agency.phone ?? "Not published"}</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Mail className="w-5 h-5 text-teal-600 shrink-0 mt-0.5" />
                <div>
                  <p className="text-xs font-semibold text-slate-500 uppercase">Email Desk</p>
                  <p className="text-sm font-medium text-slate-900">{agency.email ?? "Not published"}</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <MapPin className="w-5 h-5 text-teal-600 shrink-0 mt-0.5" />
                <div>
                  <p className="text-xs font-semibold text-slate-500 uppercase">Head Office</p>
                  <p className="text-sm font-medium text-slate-900">{agency.address ?? "Not published"}</p>
                </div>
              </div>
            </div>
          )}
        </DataState>

        {packageSlug && (
          <div className="bg-teal-50 border border-teal-100 rounded-xl p-4 mb-6 text-xs text-teal-800">
            {packageQuery.isLoading && "Loading selected tour..."}
            {packageQuery.isError && <span className="text-red-700">Selected tour could not be loaded: {packageQuery.error?.message}</span>}
            {packageQuery.data && (
              <>
                Enquiring about <strong>{packageQuery.data.title}</strong> · {formatBDT(packageQuery.data.final_price)} per person
                {departureParam && <span> · Departure {departureParam.slice(0, 8)}</span>}
              </>
            )}
          </div>
        )}

        {submitted && (
          <div className="flex items-start gap-2 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl p-4 mb-6 text-sm" role="status">
            <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold">Enquiry received.</p>
              <p className="text-xs break-all">Reference {submitted.id}</p>
            </div>
          </div>
        )}

        <form
          noValidate
          onSubmit={form.handleSubmit((values) => submit.mutate(values))}
          className="grid grid-cols-1 sm:grid-cols-2 gap-5"
        >
          <label className="text-xs font-medium text-slate-700">
            Your name *
            <input {...form.register("customer_name")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
            {form.formState.errors.customer_name && <span className="block text-red-600 text-[11px]">{form.formState.errors.customer_name.message}</span>}
          </label>
          <label className="text-xs font-medium text-slate-700">
            Phone (E.164 preferred) *
            <input {...form.register("phone")} placeholder="+8801700000000" className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
            {form.formState.errors.phone && <span className="block text-red-600 text-[11px]">{form.formState.errors.phone.message}</span>}
          </label>
          <label className="text-xs font-medium text-slate-700">
            Email (optional)
            <input type="email" {...form.register("email")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
            {form.formState.errors.email && <span className="block text-red-600 text-[11px]">{form.formState.errors.email.message}</span>}
          </label>
          <label className="text-xs font-medium text-slate-700">
            Travellers
            <input type="number" min={1} {...form.register("travellers", { valueAsNumber: true })} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
          </label>
          <label className="text-xs font-medium text-slate-700">
            Preferred travel date (optional)
            <input type="date" {...form.register("preferred_date")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
          </label>
          <label className="text-xs font-medium text-slate-700 sm:col-span-2">
            Original message / travel notes
            <textarea rows={4} {...form.register("notes")} className="mt-1 w-full border rounded-lg px-3 py-2 text-sm" />
          </label>
          <div className="sm:col-span-2 flex items-center gap-4">
            <button
              type="submit"
              disabled={submit.isPending}
              className="px-5 py-2.5 text-sm font-semibold bg-teal-600 text-white rounded-lg disabled:opacity-60"
            >
              {submit.isPending ? "Sending..." : "Send enquiry"}
            </button>
            <SubmitError message={submit.isError ? submit.error.message : null} />
          </div>
        </form>
      </div>
    </div>
  );
};
