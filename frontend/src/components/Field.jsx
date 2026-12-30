import { useId } from 'react'

export const LABEL_STYLE = 'mt-3.75 mb-1.5 block text-label font-semibold'
export const FIELD_STYLE =
  'min-h-11 w-full rounded-lg border border-stone-500 bg-white px-3 lg:min-h-10.5 lg:text-label'

// Browsers draw the arrow of a select close to the edge and ignore the padding.
// This one is as far from the edge as the text on the left.
function SelectArrow() {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 12 8"
      className="pointer-events-none absolute inset-y-0 right-3.25 my-auto h-2 w-3 fill-none stroke-stone-600 stroke-2"
    >
      <path d="m1 1.5 5 5 5-5" />
    </svg>
  )
}

// A label with its field. All other props go to the field.
// - as: input, select or textarea
// - hint: a sentence below the field
// - warning: a sentence below the hint that can appear while typing. It is null
//   as long as there is nothing to say.
export default function Field({
  as: Control = 'input',
  label,
  hint,
  warning,
  ...props
}) {
  const id = useId()
  const isSelect = Control === 'select'

  return (
    <div>
      <label htmlFor={id} className={LABEL_STYLE}>
        {label}
      </label>
      <div className="relative">
        <Control
          id={id}
          aria-describedby={hint ? `${id}-hint` : undefined}
          className={
            isSelect ? `${FIELD_STYLE} appearance-none pr-9` : FIELD_STYLE
          }
          {...props}
        />
        {isSelect && <SelectArrow />}
      </div>
      {hint && (
        <p
          id={`${id}-hint`}
          className="mt-1.25 text-sm wrap-anywhere text-stone-600"
        >
          {hint}
        </p>
      )}
      {/* The empty element is there from the start. Otherwise, some screen
          readers wouldn't announce the sentence. */}
      {warning !== undefined && (
        <p role="status" className="text-sm">
          {warning && <span className="mt-1.25 block">{warning}</span>}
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
