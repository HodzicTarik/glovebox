// A white area with its title above it.
// - link: stands on the right in the line of the title
// - hint: a sentence below the title
export default function Section({ title, link, hint, children }) {
  return (
    <section>
      <div className="mb-3.5">
        <div className="flex items-baseline justify-between gap-4">
          <h2 className="text-heading font-bold">{title}</h2>
          {link}
        </div>
        {hint && (
          <p className="mt-0.5 text-sm/5.25 text-pretty text-stone-600">{hint}</p>
        )}
      </div>
      <div className="rounded-xl border border-line bg-white px-4 py-0.5 lg:px-6 lg:py-1.5">{children}</div>
    </section>
  )
}
