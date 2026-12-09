// A pop-up that asks the student to confirm. The parent decides what the buttons do.
export default function Modal({ open, title, children, actions }) {
  if (!open) return null;
  return (
    <div className="modal-backdrop">
      <div className="modal" role="dialog" aria-modal="true" aria-label={title}>
        <h3>{title}</h3>
        {children}
        <div style={{ display: "flex", gap: "var(--space-2)", marginTop: "var(--space-3)" }}>{actions}</div>
      </div>
    </div>
  );
}
