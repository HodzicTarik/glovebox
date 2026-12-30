import { Link } from 'react-router'

const BOX =
  'inline-flex min-h-11 shrink-0 cursor-pointer items-center justify-center rounded-lg px-4 text-sm font-semibold transition-colors disabled:cursor-default disabled:bg-stone-500 disabled:text-white lg:min-h-10'

const SECOND = `${BOX} border border-caramel/40 bg-sand hover:bg-line disabled:border-stone-500`

const LINK =
  'cursor-pointer font-semibold text-caramel underline decoration-caramel/40 decoration-1 underline-offset-4 transition-colors hover:text-espresso hover:decoration-espresso'

// The action in a row of a list.
const SMALL =
  'inline-flex min-h-9 shrink-0 cursor-pointer items-center justify-center rounded-lg border bg-white px-3 text-sm/5.25 font-semibold transition-colors'

// It covers the whole row, which needs LINK_ROW from Section.jsx for this.
const WHOLE_ROW = 'after:absolute after:inset-0'

const LOOKS = {
  main: `${BOX} bg-espresso text-white hover:bg-espresso/90`,
  second: `${SECOND} text-stone-900`,
  delete: `${SECOND} text-red-700 hover:text-red-800`,
  confirm: `${BOX} bg-red-700 text-white hover:bg-red-800`,
  link: `${LINK} tap-area inline-block shrink-0`,
  linkInSentence: LINK,
  rowTodo: `${SMALL} ${WHOLE_ROW} border-caramel text-caramel group-hover:bg-caramel group-hover:text-white`,
  rowEdit: `${SMALL} ${WHOLE_ROW} border-line text-stone-900 group-hover:bg-sand`,
  rowDelete: `${SMALL} tap-area border-line text-red-700 hover:bg-sand`,
}

// Every button, and every link that isn't a whole card or the logo.
// - look: one of LOOKS. confirm is only for ConfirmDialog, and rowTodo is for
//   something that the owner still has to do.
// - to: an address in the app. It is then a link that looks the same.
// - className: only for the size and position
export default function Button({ look = 'main', to, className = '', ...props }) {
  const style = `${LOOKS[look]} ${className}`

  if (to) return <Link to={to} className={style} {...props} />
  return <button type="button" className={style} {...props} />
}
