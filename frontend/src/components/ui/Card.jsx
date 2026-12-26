export default function Card({ children, className = "", ...rest }) {
  return (
    <section
      className={`rounded-2xl border border-slate-200 bg-white p-6 shadow-sm ${className}`}
      {...rest}
    >
      {children}
    </section>
  );
}