// variant: "primary" (default), "secondary", "danger". Everything else is passed to <button>.
export default function Button({ variant = "primary", className = "", ...props }) {
  const extra = variant === "primary" ? "" : ` btn-${variant}`;
  return <button className={`btn${extra} ${className}`.trim()} {...props} />;
}
