// tone: "neutral", "success", "error", "warning", "brand". The text always says what it means (never colour alone).
export default function Badge({ tone = "neutral", children }) {
  return <span className={`badge badge-${tone}`}>{children}</span>;
}
