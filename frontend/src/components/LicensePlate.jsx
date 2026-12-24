export default function LicensePlate({ children }) {
  return (
    <span className="inline-block max-w-full rounded border border-stone-900 bg-white px-2 font-mono text-sm/5 font-bold tracking-[0.04em] wrap-anywhere text-stone-900">
      {children}
    </span>
  )
}
