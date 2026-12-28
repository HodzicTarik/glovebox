import { useId } from 'react'

export const LABEL_STYLE = 'mt-3.75 mb-1.5 block text-label font-semibold'
export const FIELD_STYLE =
  'min-h-11 w-full rounded-lg border border-stone-500 bg-white px-3 lg:min-h-10.5 lg:text-label'

// A label with its field. All other props go to the field.
// - as: input, select or textarea
// - hint: a sentence below the field
export default function Field({ as: Control = 'input', label, hint, ...props }) {
  const id = useId()

  return (
    <div>
      <label htmlFor={id} className={LABEL_STYLE}>
        {label}
      </label>
      <Control
        id={id}
        aria-describedby={hint ? `${id}-hint` : undefined}
        className={FIELD_STYLE}
        {...props}
      />
      {hint && (
        <p
          id={`${id}-hint`}
          className="mt-1.25 text-sm wrap-anywhere text-stone-600"
        >
          {hint}
        </p>
      )}
    </div>
  )
}

// Radio buttons or checkboxes that belong together, with a title above them.
export function ChoiceGroup({ title, children }) {
  return (
    <fieldset className="mt-3.75">
      <legend className="mb-1.5 text-label font-semibold">{title}</legend>
      {children}
    </fieldset>
  )
}

// One radio button or checkbox with its text. All other props go to the input.
export function Choice({ children, ...props }) {
  return (
    <label className="flex min-h-11 cursor-pointer items-center gap-2.5 wrap-anywhere lg:min-h-8 lg:text-label">
      <input className="size-4 shrink-0 accent-espresso" {...props} />
      <span>{children}</span>
    </label>
  )
}
