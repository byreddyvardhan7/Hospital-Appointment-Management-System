import { useMemo, useState } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import StatusBadge from './StatusBadge';

const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

const DOT_COLORS = {
  Booked: 'bg-[#0B5FA5]',
  'Checked In': 'bg-[#0D9488]',
  Completed: 'bg-emerald-600',
  Cancelled: 'bg-red-500',
  'No-show': 'bg-amber-500',
};

function toISODate(d) {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

export default function AppointmentCalendar({ appointments = [], title = 'Appointment Calendar' }) {
  const todayStr = toISODate(new Date());
  const [viewDate, setViewDate] = useState(() => {
    const now = new Date();
    return new Date(now.getFullYear(), now.getMonth(), 1);
  });
  const [selectedDate, setSelectedDate] = useState(todayStr);

  const byDate = useMemo(() => {
    const map = {};
    for (const appt of appointments) {
      const k = appt.appointment_date;
      if (!map[k]) map[k] = [];
      map[k].push(appt);
    }
    return map;
  }, [appointments]);

  const year = viewDate.getFullYear();
  const month = viewDate.getMonth();
  const firstDayOffset = new Date(year, month, 1).getDay();
  const daysInMonth = new Date(year, month + 1, 0).getDate();

  const cells = [];
  for (let i = 0; i < firstDayOffset; i++) cells.push(null);
  for (let d = 1; d <= daysInMonth; d++) {
    cells.push(toISODate(new Date(year, month, d)));
  }

  const selectedAppts = byDate[selectedDate] || [];

  return (
    <div className="grid gap-5 lg:grid-cols-3">
      <div className="card p-5 lg:col-span-2">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h3 className="text-base font-bold text-[#0B3B66]">{title}</h3>
            <p className="text-xs text-slate-500">
              {viewDate.toLocaleDateString('en-US', { month: 'long', year: 'numeric' })}
            </p>
          </div>
          <div className="flex gap-1.5">
            <button
              onClick={() => setViewDate(new Date(year, month - 1, 1))}
              className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-50"
              aria-label="Previous month"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
            <button
              onClick={() => {
                const now = new Date();
                setViewDate(new Date(now.getFullYear(), now.getMonth(), 1));
                setSelectedDate(todayStr);
              }}
              className="rounded-lg border border-slate-200 px-2.5 text-xs font-semibold text-[#0B3B66] hover:bg-slate-50"
            >
              Today
            </button>
            <button
              onClick={() => setViewDate(new Date(year, month + 1, 1))}
              className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-50"
              aria-label="Next month"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>

        <div className="grid grid-cols-7 gap-1 text-center text-[11px] font-bold uppercase tracking-wider text-slate-400">
          {DAYS.map((d) => (
            <div key={d} className="py-1">
              {d}
            </div>
          ))}
        </div>

        <div className="mt-1 grid grid-cols-7 gap-1.5">
          {cells.map((dateStr, idx) => {
            if (!dateStr) return <div key={`empty-${idx}`} className="h-14" />;
            const items = byDate[dateStr] || [];
            const isSelected = dateStr === selectedDate;
            const isToday = dateStr === todayStr;
            const dayNum = Number(dateStr.split('-')[2]);

            return (
              <button
                key={dateStr}
                onClick={() => setSelectedDate(dateStr)}
                className={`flex h-14 flex-col items-center justify-between rounded-xl border p-1.5 text-xs transition ${
                  isSelected
                    ? 'border-[#0D9488] bg-teal-50/80 ring-2 ring-[#0D9488]/20'
                    : isToday
                    ? 'border-sky-300 bg-sky-50/60'
                    : 'border-slate-100 bg-white hover:border-slate-300 hover:bg-slate-50'
                }`}
              >
                <span
                  className={`font-semibold ${
                    isSelected ? 'text-teal-800' : isToday ? 'text-[#0B5FA5]' : 'text-slate-700'
                  }`}
                >
                  {dayNum}
                </span>
                {items.length > 0 && (
                  <div className="flex flex-wrap items-center justify-center gap-0.5">
                    {items.slice(0, 4).map((a) => (
                      <span
                        key={a.appointment_id}
                        className={`h-1.5 w-1.5 rounded-full ${
                          DOT_COLORS[a.appointment_status] || 'bg-sky-600'
                        }`}
                      />
                    ))}
                    {items.length > 4 && (
                      <span className="text-[9px] font-bold text-slate-500">+{items.length - 4}</span>
                    )}
                  </div>
                )}
              </button>
            );
          })}
        </div>

        <div className="mt-4 flex flex-wrap gap-3 border-t border-slate-100 pt-3 text-[11px] text-slate-500">
          {Object.entries(DOT_COLORS).map(([status, color]) => (
            <span key={status} className="inline-flex items-center gap-1.5">
              <span className={`h-2 w-2 rounded-full ${color}`} /> {status}
            </span>
          ))}
        </div>
      </div>

      <div className="card p-5">
        <h4 className="text-sm font-bold text-[#0B3B66]">
          {new Date(`${selectedDate}T00:00:00`).toLocaleDateString('en-US', {
            weekday: 'long',
            month: 'short',
            day: 'numeric',
            year: 'numeric',
          })}
        </h4>
        <p className="mt-0.5 text-xs text-slate-500">{selectedAppts.length} appointment(s)</p>

        <div className="mt-4 max-h-80 space-y-2.5 overflow-y-auto pr-1">
          {selectedAppts.length === 0 ? (
            <p className="rounded-xl bg-slate-50 p-4 text-center text-xs text-slate-500">
              No appointments scheduled for this date.
            </p>
          ) : (
            selectedAppts.map((a) => (
              <div key={a.appointment_id} className="rounded-xl border border-slate-100 bg-slate-50/70 p-3">
                <div className="flex items-start justify-between gap-2">
                  <span className="text-xs font-bold text-[#0B3B66]">{a.appointment_time_12h}</span>
                  <StatusBadge status={a.appointment_status} />
                </div>
                <p className="mt-1 text-sm font-semibold text-slate-800">
                  {a.patient_name || a.doctor_name}
                </p>
                <p className="text-xs text-slate-500">{a.reason}</p>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
