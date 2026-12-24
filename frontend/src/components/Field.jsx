import { useId } from 'react'

export const LABEL_STYLE = 'mt-3.5 mb-1.25 block text-label font-medium'
export const FIELD_STYLE =
  'min-h-11 w-full rounded-md border border-stone-500 bg-white px-3 lg:min-h-10'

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
        <p id={`${id}-hint`} className="mt-1 text-sm text-stone-600">
          {hint}
        </p>
      )}
    </div>
  )
}

// Radio buttons or checkboxes that belong together, with a title above them.
export function ChoiceGroup({ title, children }) {
  return (
    <fieldset className="mt-3.5">
      <legend className="mb-1.25 text-label font-medium">{title}</legend>
      {children}
    </fieldset>
  )
}

// One radio button or checkbox with its text. All other props go to the input.
export function Choice({ children, ...props }) {
  return (
    <label className="flex min-h-11 cursor-pointer items-center gap-2.5 wrap-anywhere lg:min-h-8">
      <input className="size-4 shrink-0 accent-espresso" {...props} />
      <span>{children}</span>
    </label>
  )
}
