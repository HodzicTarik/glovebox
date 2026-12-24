import { Link } from 'react-router'

const SHAPE =
  'inline-flex min-h-11 cursor-pointer items-center justify-center rounded-lg px-4 font-medium disabled:cursor-default disabled:border-stone-500 disabled:bg-stone-500 disabled:text-white'

const LOOKS = {
  main: 'bg-espresso text-white hover:bg-espresso/90',
  second: 'border border-stone-300 bg-white text-stone-900 hover:bg-stone-100',
  delete: 'border border-red-700 bg-white text-red-700 hover:bg-red-50',
}

// - look: main, second or delete
// - to: an address in the app. The button is then a link that looks the same.
// - className: only for the size and position
export default function Button({ look = 'main', to, className = '', ...props }) {
  const style = `${SHAPE} ${LOOKS[look]} ${className}`

  if (to) return <Link to={to} className={style} {...props} />
  return <button type="button" className={style} {...props} />
}
