import { AlertCircle, LoaderCircle, Newspaper } from "lucide-react";

export function Loading({ label = "Loading" }: { label?: string }) {
  return (
    <div
      role="status"
      className="flex min-h-40 items-center justify-center gap-3 text-slate-600 dark:text-slate-300"
    >
      <LoaderCircle className="animate-spin" /> {label}…
    </div>
  );
}
export function ErrorState({
  message,
  retry,
}: {
  message: string;
  retry?: () => void;
}) {
  return (
    <div role="alert" className="card my-6 p-6 text-center">
      <AlertCircle className="mx-auto mb-3 text-red-600" />
      <p>{message}</p>
      {retry && (
        <button className="button-secondary mt-4" onClick={retry}>
          Try again
        </button>
      )}
    </div>
  );
}
export function EmptyState({
  title = "No news available",
  message = "No records match this view.",
}: {
  title?: string;
  message?: string;
}) {
  return (
    <div className="card my-6 p-10 text-center">
      <Newspaper className="mx-auto mb-3 text-emerald-700" />
      <h2 className="font-editorial text-2xl font-bold">{title}</h2>
      <p className="mt-2 text-slate-600 dark:text-slate-300">{message}</p>
    </div>
  );
}
