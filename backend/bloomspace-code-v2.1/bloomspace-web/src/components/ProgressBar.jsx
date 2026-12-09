export default function ProgressBar({ value, label }) {
  return (
    <div role="progressbar" aria-label={label} aria-valuenow={value} aria-valuemin={0}
         aria-valuemax={100}
         style={{ height: 8, background: "var(--color-border)", borderRadius: 999 }}>
      <div style={{ height: 8, width: `${value}%`, background: "var(--color-brand)",
                    borderRadius: 999 }} />
    </div>
  );
}
