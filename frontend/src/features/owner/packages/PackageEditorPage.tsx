import React, { useState, useEffect } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm, useFieldArray } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import * as z from "zod";
import { apiClient } from "@/api/client";
import { Package } from "@/types";
import {
  ArrowLeft,
  Save,
  Upload,
  Trash2,
  Star,
  Plus,
  CheckCircle,
  AlertCircle,
  Calendar,
  Layers,
  FileText,
  Image as ImageIcon,
} from "lucide-react";

const packageFormSchema = z.object({
  title: z.string().min(2, "Title must be at least 2 characters"),
  slug: z.string().min(2, "Slug must be at least 2 characters"),
  destination: z.string().min(2, "Destination is required"),
  category: z.string().max(80).default("TOUR"),
  description: z.string().optional().or(z.literal("")),
  base_price: z.coerce.number().min(0, "Base price must be positive"),
  discount: z.coerce.number().min(0).default(0),
  advance_amount: z.coerce.number().optional().nullable(),
  advance_percentage: z.coerce.number().min(0).max(100).optional().nullable(),
  booking_policy: z.string().optional().or(z.literal("")),
  cancellation_policy: z.string().optional().or(z.literal("")),
  itinerary_days: z.array(
    z.object({
      day_number: z.number().min(1),
      title: z.string().min(1, "Day title is required"),
      description: z.string().min(1, "Day description is required"),
      accommodation: z.string().optional().or(z.literal("")),
      meals: z.string().optional().or(z.literal("")),
      sort_order: z.number().default(0),
    })
  ),
  inclusions: z.array(
    z.object({
      item: z.string().min(1, "Inclusion item cannot be blank"),
      sort_order: z.number().default(0),
    })
  ),
  exclusions: z.array(
    z.object({
      item: z.string().min(1, "Exclusion item cannot be blank"),
      sort_order: z.number().default(0),
    })
  ),
});

type PackageFormData = z.infer<typeof packageFormSchema>;

export const PackageEditorPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const isNew = !id || id === "new";
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [activeTab, setActiveTab] = useState<"basics" | "itinerary" | "features" | "media" | "policies">("basics");
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [isUploading, setIsUploading] = useState(false);

  // Fetch package if editing
  const { data: existingPackage, isLoading: pkgLoading } = useQuery<Package>({
    queryKey: ["owner-package", id],
    queryFn: () => apiClient<Package>(`/api/v1/owner/packages/${id}`),
    enabled: !isNew,
  });

  const {
    register,
    handleSubmit,
    control,
    setValue,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<PackageFormData>({
    resolver: zodResolver(packageFormSchema),
    defaultValues: {
      title: "",
      slug: "",
      destination: "",
      category: "TOUR",
      description: "",
      base_price: 0,
      discount: 0,
      advance_amount: null,
      advance_percentage: null,
      booking_policy: "",
      cancellation_policy: "",
      itinerary_days: [{ day_number: 1, title: "", description: "", accommodation: "", meals: "", sort_order: 1 }],
      inclusions: [{ item: "", sort_order: 0 }],
      exclusions: [{ item: "", sort_order: 0 }],
    },
    values: existingPackage
      ? {
          title: existingPackage.title,
          slug: existingPackage.slug,
          destination: existingPackage.destination,
          category: existingPackage.category || "TOUR",
          description: existingPackage.description || "",
          base_price: Number(existingPackage.base_price),
          discount: Number(existingPackage.discount),
          advance_amount: existingPackage.advance_amount ? Number(existingPackage.advance_amount) : null,
          advance_percentage: existingPackage.advance_percentage,
          booking_policy: existingPackage.booking_policy || "",
          cancellation_policy: existingPackage.cancellation_policy || "",
          itinerary_days: existingPackage.itinerary_days.map((d, idx) => ({
            day_number: d.day_number || idx + 1,
            title: d.title,
            description: d.description,
            accommodation: d.accommodation || "",
            meals: d.meals || "",
            sort_order: d.sort_order || idx,
          })),
          inclusions: existingPackage.inclusions.map((inc, idx) => ({
            item: inc.item,
            sort_order: inc.sort_order || idx,
          })),
          exclusions: existingPackage.exclusions.map((exc, idx) => ({
            item: exc.item,
            sort_order: exc.sort_order || idx,
          })),
        }
      : undefined,
  });

  const { fields: dayFields, append: appendDay, remove: removeDay } = useFieldArray({
    control,
    name: "itinerary_days",
  });

  const { fields: incFields, append: appendInc, remove: removeInc } = useFieldArray({
    control,
    name: "inclusions",
  });

  const { fields: excFields, append: appendExc, remove: removeExc } = useFieldArray({
    control,
    name: "exclusions",
  });

  // Auto-slugify title on new packages
  const titleValue = watch("title");
  useEffect(() => {
    if (isNew && titleValue) {
      const autoSlug = titleValue
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, "-")
        .replace(/(^-|-$)+/g, "");
      setValue("slug", autoSlug);
    }
  }, [titleValue, isNew, setValue]);

  const saveMutation = useMutation({
    mutationFn: (data: PackageFormData) => {
      if (isNew) {
        return apiClient<Package>("/api/v1/owner/packages", {
          method: "POST",
          body: JSON.stringify(data),
        });
      }
      return apiClient<Package>(`/api/v1/owner/packages/${id}`, {
        method: "PUT",
        body: JSON.stringify(data),
      });
    },
    onSuccess: (saved) => {
      queryClient.invalidateQueries({ queryKey: ["owner-packages"] });
      setFeedback({ type: "success", text: "Package saved successfully." });
      if (isNew) {
        navigate(`/owner/packages/${saved.id}`, { replace: true });
      }
    },
    onError: (err: unknown) => {
      const msg = err instanceof Error ? err.message : "Failed to save package.";
      setFeedback({ type: "error", text: msg });
    },
  });

  const handleImageUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files || !e.target.files[0] || !id || isNew) return;
    const file = e.target.files[0];
    const formData = new FormData();
    formData.append("file", file);
    formData.append("is_cover", (existingPackage?.images.length === 0).toString());

    setIsUploading(true);
    setFeedback(null);
    try {
      await apiClient(`/api/v1/owner/packages/${id}/images`, {
        method: "POST",
        body: formData,
      });
      queryClient.invalidateQueries({ queryKey: ["owner-package", id] });
      setFeedback({ type: "success", text: "Image uploaded successfully." });
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Image upload failed.";
      setFeedback({ type: "error", text: msg });
    } finally {
      setIsUploading(false);
      e.target.value = "";
    }
  };

  const deleteImage = async (imageId: string) => {
    if (!id || isNew) return;
    try {
      await apiClient(`/api/v1/owner/packages/${id}/images/${imageId}`, {
        method: "DELETE",
      });
      queryClient.invalidateQueries({ queryKey: ["owner-package", id] });
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to delete image.";
      setFeedback({ type: "error", text: msg });
    }
  };

  if (!isNew && pkgLoading) {
    return (
      <div className="py-24 text-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-teal-600 mx-auto"></div>
        <p className="text-sm text-slate-500 mt-2">Loading package details...</p>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6 pb-16">
      {/* Top Bar */}
      <div className="flex items-center justify-between border-b border-slate-200 pb-4">
        <div className="flex items-center gap-3">
          <Link
            to="/owner/packages"
            className="p-1.5 text-slate-400 hover:text-slate-700 hover:bg-slate-100 rounded-lg transition"
          >
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <h1 className="text-xl font-bold text-slate-900">
              {isNew ? "Create Tour Package" : `Edit: ${existingPackage?.title}`}
            </h1>
            <p className="text-xs text-slate-500">
              {isNew ? "Draft a new tour itinerary" : `Status: ${existingPackage?.status}`}
            </p>
          </div>
        </div>

        <button
          onClick={handleSubmit((data) => saveMutation.mutate(data))}
          disabled={isSubmitting || saveMutation.isPending}
          className="inline-flex items-center gap-2 px-5 py-2 bg-teal-600 hover:bg-teal-700 text-white rounded-lg text-sm font-semibold transition shadow-sm disabled:opacity-50"
        >
          <Save className="w-4 h-4" />
          <span>{isSubmitting || saveMutation.isPending ? "Saving..." : "Save Package"}</span>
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
            <CheckCircle className="w-5 h-5 text-emerald-600 shrink-0" />
          ) : (
            <AlertCircle className="w-5 h-5 text-red-600 shrink-0" />
          )}
          <span>{feedback.text}</span>
        </div>
      )}

      {/* Tabs */}
      <div className="flex gap-2 border-b border-slate-200 pb-2 text-sm">
        {[
          { key: "basics", label: "Basics & Pricing", icon: Layers },
          { key: "itinerary", label: `Itinerary (${dayFields.length} Days)`, icon: Calendar },
          { key: "features", label: "Inclusions / Exclusions", icon: CheckCircle },
          { key: "media", label: `Photos (${existingPackage?.images.length || 0})`, icon: ImageIcon },
          { key: "policies", label: "Policies", icon: FileText },
        ].map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.key}
              type="button"
              onClick={() =>
                setActiveTab(
                  tab.key as "basics" | "itinerary" | "features" | "media" | "policies",
                )
              }
              className={`flex items-center gap-2 px-3.5 py-2 rounded-lg font-medium transition ${
                activeTab === tab.key
                  ? "bg-teal-50 text-teal-700 font-semibold"
                  : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Form Content */}
      <form onSubmit={handleSubmit((data) => saveMutation.mutate(data))}>
        {/* Tab 1: Basics & Pricing */}
        {activeTab === "basics" && (
          <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-6 shadow-sm">
            <h3 className="font-bold text-slate-900 border-b pb-2">Tour Basics</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="md:col-span-2">
                <label className="block text-sm font-semibold text-slate-800 mb-1">
                  Tour Title *
                </label>
                <input
                  type="text"
                  {...register("title")}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-teal-500 outline-none"
                  placeholder="e.g. Sajek Valley Cloud Escape (3D/2N)"
                />
                {errors.title && <p className="text-xs text-red-600 mt-1">{errors.title.message}</p>}
              </div>

              <div>
                <label className="block text-sm font-semibold text-slate-800 mb-1">
                  URL Slug *
                </label>
                <input
                  type="text"
                  {...register("slug")}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm font-mono focus:ring-2 focus:ring-teal-500 outline-none"
                  placeholder="sajek-valley-escape"
                />
                {errors.slug && <p className="text-xs text-red-600 mt-1">{errors.slug.message}</p>}
              </div>

              <div>
                <label className="block text-sm font-semibold text-slate-800 mb-1">
                  Destination *
                </label>
                <input
                  type="text"
                  {...register("destination")}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-teal-500 outline-none"
                  placeholder="e.g. Sajek, Rangamati"
                />
                {errors.destination && (
                  <p className="text-xs text-red-600 mt-1">{errors.destination.message}</p>
                )}
              </div>

              <div>
                <label className="block text-sm font-semibold text-slate-800 mb-1">
                  Category
                </label>
                <input
                  type="text"
                  {...register("category")}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-teal-500 outline-none"
                  placeholder="e.g. BEACH, HILLS, CULTURE"
                />
                {errors.category && (
                  <p className="text-xs text-red-600 mt-1">{errors.category.message}</p>
                )}
              </div>

              <div className="md:col-span-2">
                <label className="block text-sm font-semibold text-slate-800 mb-1">
                  Tour Overview & Highlights
                </label>
                <textarea
                  rows={4}
                  {...register("description")}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-teal-500 outline-none"
                  placeholder="Detailed tour highlights and travel expectations..."
                />
              </div>
            </div>

            <h3 className="font-bold text-slate-900 border-b pb-2 pt-4">Pricing & Advance (BDT)</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-6">
              <div>
                <label className="block text-sm font-semibold text-slate-800 mb-1">
                  Base Price (BDT) *
                </label>
                <input
                  type="number"
                  step="0.01"
                  {...register("base_price")}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-teal-500 outline-none font-mono"
                />
                {errors.base_price && (
                  <p className="text-xs text-red-600 mt-1">{errors.base_price.message}</p>
                )}
              </div>

              <div>
                <label className="block text-sm font-semibold text-slate-800 mb-1">
                  Discount (BDT)
                </label>
                <input
                  type="number"
                  step="0.01"
                  {...register("discount")}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-teal-500 outline-none font-mono"
                />
              </div>

              <div>
                <label className="block text-sm font-semibold text-slate-800 mb-1">
                  Advance Amount (BDT)
                </label>
                <input
                  type="number"
                  step="0.01"
                  {...register("advance_amount")}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-teal-500 outline-none font-mono"
                  placeholder="Optional flat deposit"
                />
              </div>

              <div>
                <label className="block text-sm font-semibold text-slate-800 mb-1">
                  Advance (%)
                </label>
                <input
                  type="number"
                  {...register("advance_percentage")}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-teal-500 outline-none font-mono"
                  placeholder="e.g. 50"
                />
              </div>
            </div>
          </div>
        )}

        {/* Tab 2: Itinerary Days */}
        {activeTab === "itinerary" && (
          <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-6 shadow-sm">
            <div className="flex items-center justify-between border-b pb-2">
              <h3 className="font-bold text-slate-900">Day-by-Day Itinerary Schedule</h3>
              <button
                type="button"
                onClick={() =>
                  appendDay({
                    day_number: dayFields.length + 1,
                    title: "",
                    description: "",
                    accommodation: "",
                    meals: "",
                    sort_order: dayFields.length,
                  })
                }
                className="inline-flex items-center gap-1.5 text-xs font-semibold text-teal-600 hover:text-teal-700 bg-teal-50 px-3 py-1.5 rounded-lg"
              >
                <Plus className="w-3.5 h-3.5" /> Add Day
              </button>
            </div>

            <div className="space-y-6">
              {dayFields.map((field, index) => (
                <div
                  key={field.id}
                  className="p-5 border border-slate-200 rounded-xl space-y-4 bg-slate-50/50 relative"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-sm text-teal-700 bg-teal-100/60 px-2 py-0.5 rounded">
                      Day {index + 1}
                    </span>
                    {dayFields.length > 1 && (
                      <button
                        type="button"
                        onClick={() => removeDay(index)}
                        className="text-slate-400 hover:text-red-500 p-1"
                        title="Remove Day"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div className="md:col-span-3">
                      <label className="block text-xs font-semibold text-slate-700 mb-1">
                        Day Title *
                      </label>
                      <input
                        type="text"
                        {...register(`itinerary_days.${index}.title`)}
                        className="w-full px-3 py-1.5 border border-slate-300 rounded-lg text-sm outline-none focus:ring-1 focus:ring-teal-500"
                        placeholder="e.g. Arrival in Sajek & Sunset from Helipad"
                      />
                    </div>

                    <div className="md:col-span-3">
                      <label className="block text-xs font-semibold text-slate-700 mb-1">
                        Description / Activities *
                      </label>
                      <textarea
                        rows={3}
                        {...register(`itinerary_days.${index}.description`)}
                        className="w-full px-3 py-1.5 border border-slate-300 rounded-lg text-sm outline-none focus:ring-1 focus:ring-teal-500"
                        placeholder="Detailed itinerary points and schedule for this day..."
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-slate-700 mb-1">
                        Accommodation
                      </label>
                      <input
                        type="text"
                        {...register(`itinerary_days.${index}.accommodation`)}
                        className="w-full px-3 py-1.5 border border-slate-300 rounded-lg text-sm outline-none"
                        placeholder="e.g. Hotel / Eco Cottage"
                      />
                    </div>

                    <div className="md:col-span-2">
                      <label className="block text-xs font-semibold text-slate-700 mb-1">
                        Included Meals
                      </label>
                      <input
                        type="text"
                        {...register(`itinerary_days.${index}.meals`)}
                        className="w-full px-3 py-1.5 border border-slate-300 rounded-lg text-sm outline-none"
                        placeholder="e.g. Breakfast, Lunch, Dinner"
                      />
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tab 3: Inclusions / Exclusions */}
        {activeTab === "features" && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4 shadow-sm">
              <div className="flex items-center justify-between border-b pb-2">
                <h3 className="font-bold text-emerald-800 text-sm">Package Inclusions</h3>
                <button
                  type="button"
                  onClick={() => appendInc({ item: "", sort_order: incFields.length })}
                  className="text-xs font-semibold text-emerald-600 hover:text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-lg"
                >
                  + Add Item
                </button>
              </div>
              <div className="space-y-2">
                {incFields.map((field, index) => (
                  <div key={field.id} className="flex items-center gap-2">
                    <input
                      type="text"
                      {...register(`inclusions.${index}.item`)}
                      className="flex-1 px-3 py-1.5 border border-slate-200 rounded-lg text-xs outline-none focus:border-emerald-500"
                      placeholder="e.g. AC Bus transportation"
                    />
                    <button
                      type="button"
                      onClick={() => removeInc(index)}
                      className="text-slate-400 hover:text-red-500 p-1"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4 shadow-sm">
              <div className="flex items-center justify-between border-b pb-2">
                <h3 className="font-bold text-rose-800 text-sm">Package Exclusions</h3>
                <button
                  type="button"
                  onClick={() => appendExc({ item: "", sort_order: excFields.length })}
                  className="text-xs font-semibold text-rose-600 hover:text-rose-700 bg-rose-50 px-2.5 py-1 rounded-lg"
                >
                  + Add Item
                </button>
              </div>
              <div className="space-y-2">
                {excFields.map((field, index) => (
                  <div key={field.id} className="flex items-center gap-2">
                    <input
                      type="text"
                      {...register(`exclusions.${index}.item`)}
                      className="flex-1 px-3 py-1.5 border border-slate-200 rounded-lg text-xs outline-none focus:border-rose-500"
                      placeholder="e.g. Personal expenses"
                    />
                    <button
                      type="button"
                      onClick={() => removeExc(index)}
                      className="text-slate-400 hover:text-red-500 p-1"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Tab 4: Photos / Media Gallery */}
        {activeTab === "media" && (
          <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-6 shadow-sm">
            <div className="flex items-center justify-between border-b pb-2">
              <div>
                <h3 className="font-bold text-slate-900">Photos Gallery</h3>
                <p className="text-xs text-slate-500">
                  Upload cover and tour highlights (JPG, PNG, WebP up to 5MB).
                </p>
              </div>

              {!isNew && (
                <label className="inline-flex items-center gap-2 px-3 py-1.5 bg-teal-600 hover:bg-teal-700 text-white rounded-lg text-xs font-medium cursor-pointer shadow-sm">
                  <Upload className="w-3.5 h-3.5" />
                  <span>{isUploading ? "Uploading..." : "Upload Photo"}</span>
                  <input
                    type="file"
                    accept="image/*"
                    onChange={handleImageUpload}
                    disabled={isUploading}
                    className="hidden"
                  />
                </label>
              )}
            </div>

            {isNew && (
              <div className="p-4 bg-amber-50 text-amber-800 rounded-xl text-xs">
                Save the basic package details first to enable photo uploads.
              </div>
            )}

            {!isNew && existingPackage?.images && (
              <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4">
                {existingPackage.images.map((img) => (
                  <div
                    key={img.id}
                    className="group relative border border-slate-200 rounded-xl overflow-hidden bg-slate-50 shadow-sm"
                  >
                    <div className="h-32 w-full overflow-hidden">
                      <img
                        src={img.url || ""}
                        alt={img.caption || ""}
                        className="w-full h-full object-cover"
                      />
                    </div>
                    {img.is_cover && (
                      <span className="absolute top-2 left-2 bg-teal-600 text-white text-[10px] font-bold px-2 py-0.5 rounded-full flex items-center gap-1 shadow">
                        <Star className="w-3 h-3 fill-current" /> Cover
                      </span>
                    )}
                    <button
                      type="button"
                      onClick={() => deleteImage(img.id)}
                      className="absolute top-2 right-2 p-1 bg-white/90 hover:bg-red-500 hover:text-white rounded-full text-slate-600 transition shadow"
                      title="Delete Image"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Tab 5: Policies */}
        {activeTab === "policies" && (
          <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-6 shadow-sm">
            <h3 className="font-bold text-slate-900 border-b pb-2">Tour Policies</h3>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-semibold text-slate-800 mb-1">
                  Booking & Confirmation Policy
                </label>
                <textarea
                  rows={4}
                  {...register("booking_policy")}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-1 focus:ring-teal-500"
                  placeholder="Specify advance payment timelines and passport/NID submission guidelines..."
                />
              </div>

              <div>
                <label className="block text-sm font-semibold text-slate-800 mb-1">
                  Cancellation & Refund Policy
                </label>
                <textarea
                  rows={4}
                  {...register("cancellation_policy")}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-1 focus:ring-teal-500"
                  placeholder="State cancellation deductions and refund conditions..."
                />
              </div>
            </div>
          </div>
        )}
      </form>
    </div>
  );
};
