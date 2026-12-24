export default function LicensePlate({ children }) {
  return (
    <span className="inline-block max-w-full rounded border border-stone-900 bg-white px-2 font-mono leading-5.5 font-bold wrap-anywhere text-stone-900">
      {children}
    </span>
  )
}
