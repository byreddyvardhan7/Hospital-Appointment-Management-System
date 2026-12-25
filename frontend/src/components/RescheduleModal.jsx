import { useEffect, useState } from 'react';
import { CalendarClock, X } from 'lucide-react';
import api, { getErrorMessage } from '../api/client';

function todayISO() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

export default function RescheduleModal({ appointment, onClose, onSuccess }) {
  const minDate = todayISO();
  const [newDate, setNewDate] = useState(
    appointment.appointment_date >= minDate ? appointment.appointment_date : minDate
  );
  const [slots, setSlots] = useState([]);
  const [selectedTime, setSelectedTime] = useState('');
  const [loadingSlots, setLoadingSlots] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function loadSlots() {
      setLoadingSlots(true);
      setError('');
      setSelectedTime('');
      try {
        const { data } = await api.get(`/api/doctors/${appointment.doctor_id}/slots`, {
          params: { date: newDate, exclude_appointment_id: appointment.appointment_id },
        });
        if (active) setSlots(data.slots || []);
      } catch (err) {
        if (active) setError(getErrorMessage(err, 'Failed to load open slots.'));
      } finally {
        if (active) setLoadingSlots(false);
      }
    }
    loadSlots();
    return () => {
      active = false;
    };
  }, [appointment.appointment_id, appointment.doctor_id, newDate]);

  const handleConfirm = async (e) => {
    e.preventDefault();
    if (!selectedTime) {
      setError('Please pick a new time slot.');
      return;
    }
    setSubmitting(true);
    setError('');
    try {
      const { data } = await api.post(`/api/appointments/${appointment.appointment_id}/reschedule`, {
        new_date: newDate,
        new_time: selectedTime,
      });
      onSuccess(data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-sm">
      <div className="card w-full max-w-lg p-6 shadow-xl">
        <div className="flex items-start justify-between gap-3 border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
              <CalendarClock className="h-5 w-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-[#0B3B66]">Reschedule Appointment</h3>
              <p className="text-xs text-slate-500">
                {appointment.appointment_code} • {appointment.doctor_name}
              </p>
            </div>
          </div>
          <button onClick={onClose} className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700">
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleConfirm} className="mt-4 space-y-4">
          {error && (
            <div className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-700">
              {error}
            </div>
          )}

          <div>
            <label className="label-text">New Date</label>
            <input
              type="date"
              className="input-field"
              value={newDate}
              min={minDate}
              onChange={(e) => setNewDate(e.target.value)}
              required
            />
          </div>

          <div>
            <label className="label-text">Available Time Slots</label>
            {loadingSlots ? (
              <p className="text-xs text-slate-500">Loading available slots...</p>
            ) : slots.length === 0 ? (
              <p className="rounded-xl bg-amber-50 px-3 py-2.5 text-xs font-medium text-amber-800">
                No available slots on this date. Please choose another date.
              </p>
            ) : (
              <div className="grid max-h-48 grid-cols-3 gap-2 overflow-y-auto pr-1 sm:grid-cols-4">
                {slots.map((s) => (
                  <button
                    type="button"
                    key={s.time}
                    onClick={() => setSelectedTime(s.time)}
                    className={`rounded-xl border px-2 py-2 text-xs font-semibold transition ${
                      selectedTime === s.time
                        ? 'border-[#0D9488] bg-[#0D9488] text-white shadow-sm'
                        : 'border-slate-200 bg-white text-slate-700 hover:border-[#0B5FA5] hover:bg-sky-50'
                    }`}
                  >
                    {s.label}
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="flex justify-end gap-2.5 border-t border-slate-100 pt-4">
            <button type="button" onClick={onClose} className="btn-secondary">
              Close
            </button>
            <button type="submit" disabled={submitting || !selectedTime} className="btn-primary">
              {submitting ? 'Rescheduling...' : 'Confirm Reschedule'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
