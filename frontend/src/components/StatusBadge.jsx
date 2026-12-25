const STYLES = {
  Booked: 'bg-sky-50 text-sky-700 border-sky-200',
  'Checked In': 'bg-teal-50 text-teal-700 border-teal-200',
  Completed: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  Cancelled: 'bg-red-50 text-red-700 border-red-200',
  'No-show': 'bg-amber-50 text-amber-800 border-amber-200',
};

export default function StatusBadge({ status }) {
  const cls = STYLES[status] || STYLES.Booked;
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cls}`}>
      {status}
    </span>
  );
}
