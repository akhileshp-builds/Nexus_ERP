import { Loader2 } from "lucide-react";

export default function LoadingSpinner({ label = "Loading...", fullScreen = false }) {
  const content = (
    <div className="flex items-center justify-center gap-2 text-sm text-slate-600">
      <Loader2 className="h-5 w-5 animate-spin text-indigo-600" />
      <span>{label}</span>
    </div>
  );

  if (fullScreen) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        {content}
      </div>
    );
  }

  return <div className="py-10">{content}</div>;
}
