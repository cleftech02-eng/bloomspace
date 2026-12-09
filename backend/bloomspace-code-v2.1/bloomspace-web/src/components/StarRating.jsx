export default function StarRating({ value, max = 5 }) {
  return (
    <span aria-label={`${value} out of ${max} stars`}>
      {Array.from({ length: max }, (_, i) => (
        <span key={i} style={{ color: i < value ? "var(--color-star)" : "var(--color-border)" }}>
          {"\u2605"}
        </span>
      ))}
    </span>
  );
}
