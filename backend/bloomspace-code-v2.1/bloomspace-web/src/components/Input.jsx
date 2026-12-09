// A labelled input or textarea with an optional error message underneath.
export default function Input({ label, error, multiline = false, ...props }) {
  const Tag = multiline ? "textarea" : "input";
  return (
    <label className={`field${error ? " has-error" : ""}`}>
      {label}
      <Tag aria-invalid={!!error} {...props} />
      {error && <span role="alert" style={{ color: "var(--color-error)" }}>{error}</span>}
    </label>
  );
}
