import { Link } from 'react-router'

const BOX =
  'inline-flex min-h-11 shrink-0 cursor-pointer items-center justify-center rounded-md px-4 text-label font-medium disabled:cursor-default disabled:bg-stone-500 disabled:text-white lg:min-h-9 lg:px-3.5 lg:text-sm'

const TEXT =
  'tap-area inline-block shrink-0 cursor-pointer hover:underline focus-visible:underline'

const LOOKS = {
  main: `${BOX} bg-espresso text-white hover:bg-espresso/90`,
  second: `${BOX} bg-sand text-stone-900 hover:bg-line`,
  delete: `${BOX} bg-sand text-red-700 hover:bg-line`,
  confirm: `${BOX} bg-red-700 text-white hover:bg-red-800`,
  link: `${TEXT} font-medium text-caramel hover:text-espresso`,
  deleteLink: `${TEXT} text-red-700 hover:text-red-800`,
  linkInSentence: 'text-caramel underline hover:text-espresso',
}

// Every button, and every link that isn't a whole card or the logo.
// - look: one of LOOKS. confirm is only for ConfirmDialog.
// - to: an address in the app. It is then a link that looks the same.
// - className: only for the size and position
export default function Button({ look = 'main', to, className = '', ...props }) {
  const style = `${LOOKS[look]} ${className}`

  if (to) return <Link to={to} className={style} {...props} />
  return <button type="button" className={style} {...props} />
}
