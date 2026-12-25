const ACCENTS = {
  blue: 'border-t-[#0B5FA5]',
  teal: 'border-t-[#0D9488]',
  green: 'border-t-emerald-600',
  amber: 'border-t-amber-500',
  red: 'border-t-red-600',
  slate: 'border-t-slate-500',
};

export default function MetricCard({ label, value, note, accent = 'blue', icon: Icon }) {
  return (
    <div className={`card border-t-4 ${ACCENTS[accent] || ACCENTS.blue} p-5`}>
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
            {label}
          </p>
          <p className="mt-1.5 text-3xl font-extrabold text-[#0B3B66]">{value}</p>
          {note && <p className="mt-1 text-xs text-slate-500">{note}</p>}
        </div>
        {Icon && (
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-sky-50 text-[#0B5FA5]">
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>
    </div>
  );
}
