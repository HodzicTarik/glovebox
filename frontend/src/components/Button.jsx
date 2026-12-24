export default function Button(props) {
  return (
    <button
      type="button"
      className="min-h-11 w-full cursor-pointer rounded-lg bg-slate-900 px-4 font-medium text-white hover:bg-slate-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900 disabled:cursor-default disabled:bg-slate-500"
      {...props}
    />
  )
}
