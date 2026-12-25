import { Award, CalendarClock, DollarSign } from 'lucide-react';

function getInitials(name = '') {
  const parts = name.replace(/^Dr\.\s*/i, '').trim().split(/\s+/);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return (parts[0]?.slice(0, 2) || 'DR').toUpperCase();
}

export default function DoctorCard({ doctor, onBook, onViewProfile, showSlots = false }) {
  const nextLabel = doctor.next_available_date
    ? new Date(`${doctor.next_available_date}T00:00:00`).toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        year: 'numeric',
      })
    : 'No open slots soon';

  return (
    <div className="card flex h-full flex-col justify-between p-5 transition hover:border-teal-300 hover:shadow-md">
      <div>
        <div className="flex items-start gap-3.5">
          <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-[#0B5FA5] to-[#0D9488] text-base font-extrabold text-white shadow-sm">
            {getInitials(doctor.full_name)}
          </div>
          <div className="min-w-0">
            <h3 className="truncate text-lg font-bold text-[#0B3B66]">{doctor.full_name}</h3>
            <p className="truncate text-xs text-slate-500">{doctor.qualification}</p>
            <span className="mt-2 inline-block rounded-full border border-teal-200 bg-teal-50 px-2.5 py-0.5 text-xs font-semibold text-teal-700">
              {doctor.specialization}
            </span>
          </div>
        </div>

        <p className="mt-3 line-clamp-2 text-sm text-slate-600">
          {doctor.bio || 'Dedicated specialist providing patient-centered care.'}
        </p>

        <div className="mt-4 flex flex-wrap gap-x-4 gap-y-2 border-t border-slate-100 pt-3 text-xs font-medium text-slate-600">
          <span className="inline-flex items-center gap-1">
            <Award className="h-3.5 w-3.5 text-[#0B5FA5]" /> {doctor.experience} yrs exp
          </span>
          <span className="inline-flex items-center gap-1">
            <DollarSign className="h-3.5 w-3.5 text-emerald-600" /> ${Number(doctor.consultation_fee).toFixed(0)}
          </span>
          <span
            className={`inline-flex items-center gap-1 ${
              doctor.next_available_date ? 'text-teal-700' : 'text-amber-700'
            }`}
          >
            <CalendarClock className="h-3.5 w-3.5" /> {nextLabel}
          </span>
        </div>

        {showSlots && doctor.sample_slots?.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-1.5">
            {doctor.sample_slots.map((s) => (
              <span
                key={s.time}
                className="rounded-lg border border-sky-100 bg-sky-50 px-2 py-0.5 text-[11px] font-semibold text-sky-800"
              >
                {s.label}
              </span>
            ))}
          </div>
        )}
      </div>

      {(onBook || onViewProfile) && (
        <div className="mt-4 flex gap-2.5 pt-2">
          {onBook && (
            <button onClick={() => onBook(doctor)} className="btn-primary flex-1">
              Book Appointment
            </button>
          )}
          {onViewProfile && (
            <button onClick={() => onViewProfile(doctor)} className="btn-secondary">
              Profile
            </button>
          )}
        </div>
      )}
    </div>
  );
}
