import { useId } from 'react'

export const LABEL_STYLE = 'mt-3.5 mb-1.25 block text-label font-medium'
export const FIELD_STYLE =
  'min-h-11 w-full rounded-md border border-stone-500 bg-white px-3 lg:min-h-10'

// A label with its field. All other props go to the field.
// - as: input or select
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
