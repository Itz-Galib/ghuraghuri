import React from "react";
import { AlertCircle, Inbox, LoaderCircle } from "lucide-react";

export const PageHeader: React.FC<{ title: string; subtitle?: string; actions?: React.ReactNode }> = ({
  title,
  subtitle,
  actions,
}) => (
  <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3 mb-6">
    <div>
      <h2 className="text-2xl font-bold text-slate-900">{title}</h2>
      {subtitle && <p className="text-sm text-slate-500 mt-1">{subtitle}</p>}
    </div>
    {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
  </div>
);

export const LoadingState: React.FC<{ label?: string }> = ({ label = "Loading data..." }) => (
  <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center">
    <LoaderCircle className="w-7 h-7 text-teal-600 animate-spin mx-auto mb-3" />
    <p className="text-sm text-slate-500">{label}</p>
  </div>
);

export const ErrorState: React.FC<{ message: string; onRetry?: () => void }> = ({
  message,
  onRetry,
}) => (
  <div
    role="alert"
    className="bg-red-50 border border-red-200 rounded-2xl p-8 text-center text-red-800"
  >
    <AlertCircle className="w-8 h-8 mx-auto mb-3" />
    <p className="text-sm font-semibold">Could not load this screen</p>
    <p className="text-xs mt-1 break-words">{message}</p>
    {onRetry && (
      <button
        type="button"
        onClick={onRetry}
        className="mt-4 px-4 py-2 text-xs font-semibold bg-red-600 text-white rounded-lg hover:bg-red-700"
      >
        Try again
      </button>
    )}
  </div>
);

export const EmptyState: React.FC<{ title: string; message?: string }> = ({ title, message }) => (
  <div className="bg-white rounded-2xl border border-dashed border-slate-300 p-10 text-center">
    <Inbox className="w-8 h-8 text-slate-300 mx-auto mb-3" />
    <p className="text-sm font-semibold text-slate-700">{title}</p>
    {message && <p className="text-xs text-slate-500 mt-1">{message}</p>}
  </div>
);

interface DataStateProps<T> {
  isLoading: boolean;
  isError: boolean;
  error?: Error | null;
  data: T | undefined;
  isEmpty?: boolean;
  emptyTitle?: string;
  emptyMessage?: string;
  onRetry?: () => void;
  children: (data: T) => React.ReactNode;
}

export function DataState<T>({
  isLoading,
  isError,
  error,
  data,
  isEmpty,
  emptyTitle = "Nothing here yet",
  emptyMessage,
  onRetry,
  children,
}: DataStateProps<T>) {
  if (isLoading) return <LoadingState />;
  if (isError) return <ErrorState message={error?.message ?? "Unknown error"} onRetry={onRetry} />;
  if (!data || isEmpty) return <EmptyState title={emptyTitle} message={emptyMessage} />;
  return <>{children(data)}</>;
}

export const Badge: React.FC<{ children: React.ReactNode; tone?: "teal" | "amber" | "red" | "slate" }> = ({
  children,
  tone = "slate",
}) => {
  const tones: Record<string, string> = {
    teal: "bg-teal-50 text-teal-700",
    amber: "bg-amber-50 text-amber-700",
    red: "bg-red-50 text-red-700",
    slate: "bg-slate-100 text-slate-700",
  };
  return (
    <span className={`inline-flex px-2 py-0.5 rounded-full text-[11px] font-semibold ${tones[tone]}`}>
      {children}
    </span>
  );
};

export const SubmitError: React.FC<{ message: string | null }> = ({ message }) =>
  message ? (
    <p role="alert" className="text-xs text-red-700 bg-red-50 border border-red-200 rounded-lg p-2">
      {message}
    </p>
  ) : null;
