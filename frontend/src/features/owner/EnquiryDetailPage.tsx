import React, { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowLeft, FilePlus2, UserRoundCheck } from "lucide-react";
import { apiClient } from "@/api/client";
import { Badge, DataState, EmptyState, PageHeader, SubmitError } from "@/components/ui";
import { formatDate, formatDateTime } from "@/lib/dates";
import { ENQUIRY_STATUSES, type Enquiry, type EnquiryStatus } from "@/types/domain";

const noteSchema = z.object({ note_text: z.string().min(1, "Write a note first") });
type NoteValues = z.infer<typeof noteSchema>;

const followUpSchema = z.object({
  follow_up_date: z.string().optional(),
});
type FollowUpValues = z.infer<typeof followUpSchema>;

export const EnquiryDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const queryClient = useQueryClient();
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  const query = useQuery<Enquiry>({
    queryKey: ["owner", "enquiry", id],
    queryFn: () => apiClient<Enquiry>(`/api/v1/owner/enquiries/${id}`),
    enabled: !!id,
  });

  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["owner", "enquiry", id] });
    void queryClient.invalidateQueries({ queryKey: ["owner", "enquiries"] });
  };

  const statusMutation = useMutation({
    mutationFn: (status: EnquiryStatus) =>
      apiClient<Enquiry>(`/api/v1/owner/enquiries/${id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      }),
    onSuccess: invalidate,
    onError: (error: Error) => setStatusMessage(error.message),
  });

  const matchMutation = useMutation({
    mutationFn: (confirm: boolean) =>
      apiClient<Enquiry>(`/api/v1/owner/enquiries/${id}/confirm-customer?confirm=${confirm}`, {
        method: "POST",
      }),
    onSuccess: invalidate,
  });

  const noteForm = useForm<NoteValues>({
    resolver: zodResolver(noteSchema),
    defaultValues: { note_text: "" },
  });
  const noteMutation = useMutation({
    mutationFn: (values: NoteValues) =>
      apiClient(`/api/v1/owner/enquiries/${id}/notes`, {
        method: "POST",
        body: JSON.stringify(values),
      }),
    onSuccess: () => {
      noteForm.reset();
      invalidate();
    },
  });

  const followUpForm = useForm<FollowUpValues>({
    resolver: zodResolver(followUpSchema),
    defaultValues: { follow_up_date: "" },
  });
  const followUpMutation = useMutation({
    mutationFn: (values: FollowUpValues) =>
      apiClient(`/api/v1/owner/enquiries/${id}/follow-up`, {
        method: "PATCH",
        body: JSON.stringify({
          follow_up_date: values.follow_up_date
            ? new Date(values.follow_up_date).toISOString()
            : null,
        }),
      }),
    onSuccess: invalidate,
  });

  return (
    <div className="space-y-6">
      <Link to="/owner/enquiries" className="inline-flex items-center gap-1 text-xs text-teal-700">
        <ArrowLeft className="w-3.5 h-3.5" /> Back to enquiries
      </Link>
      <DataState
        isLoading={query.isLoading}
        isError={query.isError}
        error={query.error}
        data={query.data}
        onRetry={() => void query.refetch()}
        emptyTitle="Enquiry not found"
      >
        {(enquiry) => (
          <>
            <PageHeader
              title={enquiry.customer_name}
              subtitle={`${enquiry.source.replace(/_/g, " ")} · ${formatDateTime(enquiry.created_at)}`}
              actions={
                <Link
                  to={`/owner/quotations/new?enquiry=${enquiry.id}`}
                  className="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-semibold bg-teal-600 text-white rounded-lg"
                >
                  <FilePlus2 className="w-4 h-4" /> Prepare quotation
                </Link>
              }
            />

            {enquiry.possible_match_customer_id && (
              <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 flex flex-wrap items-center justify-between gap-3">
                <p className="text-xs text-amber-800">
                  Possible existing customer: <strong>{enquiry.possible_match_customer_name}</strong>.
                  Confirm before attaching this enquiry.
                </p>
                <button
                  type="button"
                  onClick={() => matchMutation.mutate(true)}
                  disabled={matchMutation.isPending}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold bg-amber-600 text-white rounded-lg disabled:opacity-60"
                >
                  <UserRoundCheck className="w-3.5 h-3.5" /> Confirm match
                </button>
              </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
              <section className="bg-white rounded-2xl border border-slate-200 p-5 lg:col-span-2 space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="font-bold text-slate-900">Enquiry details</h3>
                  <Badge tone="teal">{enquiry.status.replace(/_/g, " ")}</Badge>
                </div>
                <dl className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
                  <div><dt className="text-xs text-slate-500">Customer</dt><dd className="font-medium">{enquiry.customer_name}</dd></div>
                  <div><dt className="text-xs text-slate-500">Phone</dt><dd className="break-all">{enquiry.phone_normalized ?? "—"}</dd></div>
                  <div><dt className="text-xs text-slate-500">Email</dt><dd className="break-all">{enquiry.email ?? "—"}</dd></div>
                  <div><dt className="text-xs text-slate-500">Source</dt><dd>{enquiry.source.replace(/_/g, " ")}</dd></div>
                  <div><dt className="text-xs text-slate-500">Interested package</dt><dd>{enquiry.package_title ?? "—"}</dd></div>
                  <div><dt className="text-xs text-slate-500">Preferred date</dt><dd>{enquiry.preferred_date ? formatDate(enquiry.preferred_date) : "Not set"}</dd></div>
                  <div><dt className="text-xs text-slate-500">Travellers</dt><dd>{enquiry.travellers}</dd></div>
                  <div><dt className="text-xs text-slate-500">Created</dt><dd>{formatDateTime(enquiry.created_at)}</dd></div>
                  <div className="sm:col-span-2">
                    <dt className="text-xs text-slate-500">Original message</dt>
                    <dd className="whitespace-pre-line break-words">{enquiry.notes ?? "—"}</dd>
                  </div>
                  <div>
                    <dt className="text-xs text-slate-500">Follow-up</dt>
                    <dd>{enquiry.follow_up_date ? formatDateTime(enquiry.follow_up_date) : "Not set"}</dd>
                  </div>
                </dl>

                <div className="border-t border-slate-100 pt-4 flex flex-wrap items-end gap-3">
                  <label className="text-xs font-medium text-slate-700">
                    Status
                    <select
                      aria-label="Change enquiry status"
                      defaultValue={enquiry.status}
                      onChange={(event) => {
                        setStatusMessage(null);
                        statusMutation.mutate(event.target.value as EnquiryStatus);
                      }}
                      disabled={statusMutation.isPending}
                      className="mt-1 block border rounded-lg px-3 py-2 text-sm"
                    >
                      {ENQUIRY_STATUSES.map((status) => (
                        <option key={status} value={status}>
                          {status.replace(/_/g, " ")}
                        </option>
                      ))}
                    </select>
                  </label>
                  <SubmitError message={statusMessage} />
                </div>

                <form
                  noValidate
                  onSubmit={followUpForm.handleSubmit((values) => followUpMutation.mutate(values))}
                  className="border-t border-slate-100 pt-4 flex flex-wrap items-end gap-3"
                >
                  <label className="text-xs font-medium text-slate-700">
                    Set follow-up date
                    <input
                      type="datetime-local"
                      {...followUpForm.register("follow_up_date")}
                      className="mt-1 block border rounded-lg px-3 py-2 text-sm"
                    />
                  </label>
                  <button
                    type="submit"
                    disabled={followUpMutation.isPending}
                    className="px-3 py-2 text-xs font-semibold bg-slate-800 text-white rounded-lg disabled:opacity-60"
                  >
                    Save
                  </button>
                  <SubmitError message={followUpMutation.isError ? followUpMutation.error.message : null} />
                </form>
              </section>

              <section className="bg-white rounded-2xl border border-slate-200 p-5 space-y-4">
                <h3 className="font-bold text-slate-900">Append-only notes</h3>
                {enquiry.notes_history.length === 0 ? (
                  <EmptyState title="No notes yet" message="Add the first note below." />
                ) : (
                  <ol className="space-y-3 max-h-80 overflow-y-auto">
                    {enquiry.notes_history.map((note) => (
                      <li key={note.id} className="border-l-2 border-teal-200 pl-3 text-xs">
                        <p className="text-slate-700 whitespace-pre-line">{note.note_text}</p>
                        <p className="text-slate-400 mt-1">
                          {note.author_name} · {formatDateTime(note.created_at)}
                        </p>
                      </li>
                    ))}
                  </ol>
                )}
                <form
                  noValidate
                  onSubmit={noteForm.handleSubmit((values) => noteMutation.mutate(values))}
                  className="space-y-2"
                >
                  <textarea
                    aria-label="New enquiry note"
                    rows={3}
                    {...noteForm.register("note_text")}
                    className="w-full border rounded-lg px-3 py-2 text-sm"
                  />
                  {noteForm.formState.errors.note_text && (
                    <p className="text-[11px] text-red-600">{noteForm.formState.errors.note_text.message}</p>
                  )}
                  <button
                    type="submit"
                    disabled={noteMutation.isPending}
                    className="px-3 py-2 text-xs font-semibold bg-teal-600 text-white rounded-lg disabled:opacity-60"
                  >
                    Add note
                  </button>
                  <SubmitError message={noteMutation.isError ? noteMutation.error.message : null} />
                </form>
              </section>
            </div>
          </>
        )}
      </DataState>
    </div>
  );
};
