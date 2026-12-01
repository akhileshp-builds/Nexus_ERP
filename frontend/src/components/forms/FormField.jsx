export default function FormField({
  label,
  name,
  error,
  required = false,
  helpText,
  children,
}) {
  return (
    <div className="space-y-1.5">
      {label ? (
        <label
          htmlFor={name}
          className="block text-sm font-medium text-slate-700"
        >
          {label}
          {required ? <span className="ml-0.5 text-rose-600">*</span> : null}
        </label>
      ) : null}
      {children}
      {helpText && !error ? (
        <p className="text-xs text-slate-500">{helpText}</p>
      ) : null}
      {error ? (
        <p className="text-xs font-medium text-rose-600">{error}</p>
      ) : null}
    </div>
  );
}
