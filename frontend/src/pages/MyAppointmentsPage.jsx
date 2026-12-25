import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarClock, CalendarPlus, XCircle } from 'lucide-react';
import api, { getErrorMessage } from '../api/client';
import Layout from '../components/Layout';
import StatusBadge from '../components/StatusBadge';
import RescheduleModal from '../components/RescheduleModal';
import { EmptyState, PageHeader, Toast } from '../components/Feedback';

function todayISO() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

export default function MyAppointmentsPage() {
  const [appointments, setAppointments] = useState([]);
  const [statusFilter, setStatusFilter] = useState('All');
  const [tab, setTab] = useState('upcoming');
  const [loading, setLoading] = useState(true);
  const [rescheduleTarget, setRescheduleTarget] = useState(null);
  const [feedback, setFeedback] = useState({ message: '', type: 'success' });

  const loadAppointments = async () => {
    setLoading(true);
    try {
      const { data } = await api.get('/api/appointments/mine', {
        params: { status: statusFilter },
      });
      setAppointments(data.appointments || []);
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAppointments();
  }, [statusFilter]);

  const handleCancel = async (appt) => {
    if (!window.confirm(`Cancel appointment ${appt.appointment_code} with ${appt.doctor_name}? The slot will be released.`)) {
      return;
    }
    try {
      await api.post(`/api/appointments/${appt.appointment_id}/cancel`);
      setFeedback({ message: `Appointment ${appt.appointment_code} cancelled and slot released.`, type: 'success' });
      loadAppointments();
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    }
  };

  const today = todayISO();
  const upcoming = appointments.filter(
    (a) => ['Booked', 'Checked In'].includes(a.appointment_status) && a.appointment_date >= today
  );
  const history = appointments.filter((a) => !upcoming.includes(a));
  const displayed = tab === 'upcoming' ? upcoming : history;

  return (
    <Layout>
      <PageHeader
        title="My Appointments"
        subtitle="View upcoming and past visits, cancel bookings, or reschedule atomically."
        action={
          <Link to="/book" className="btn-primary">
            <CalendarPlus className="h-4 w-4" /> Book New
          </Link>
        }
      />

      <Toast
        message={feedback.message}
        type={feedback.type}
        onClose={() => setFeedback({ message: '', type: 'success' })}
      />

      <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="inline-flex rounded-xl border border-slate-200 bg-white p-1">
          <button
            onClick={() => setTab('upcoming')}
            className={`rounded-lg px-4 py-2 text-xs font-bold transition ${
              tab === 'upcoming' ? 'bg-[#0B5FA5] text-white' : 'text-slate-600 hover:bg-slate-50'
            }`}
          >
            Upcoming ({upcoming.length})
          </button>
          <button
            onClick={() => setTab('history')}
            className={`rounded-lg px-4 py-2 text-xs font-bold transition ${
              tab === 'history' ? 'bg-[#0B5FA5] text-white' : 'text-slate-600 hover:bg-slate-50'
            }`}
          >
            History ({history.length})
          </button>
        </div>

        <select
          className="input-field w-full sm:w-52"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
        >
          {['All', 'Booked', 'Checked In', 'Completed', 'Cancelled', 'No-show'].map((s) => (
            <option key={s} value={s}>
              {s === 'All' ? 'All Statuses' : s}
            </option>
          ))}
        </select>
      </div>

      {loading ? (
        <div className="card p-10 text-center text-sm text-slate-500">Loading appointments...</div>
      ) : displayed.length === 0 ? (
        <EmptyState
          title={tab === 'upcoming' ? 'No upcoming appointments' : 'No appointment history'}
          description={tab === 'upcoming' ? 'Book an open slot with a specialist today.' : 'Completed or cancelled visits will appear here.'}
        />
      ) : (
        <div className="space-y-3.5">
          {displayed.map((a) => (
            <div key={a.appointment_id} className="card p-5">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-base font-bold text-[#0B3B66]">{a.doctor_name}</h3>
                    <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-xs font-semibold text-teal-700">
                      {a.specialization}
                    </span>
                    <StatusBadge status={a.appointment_status} />
                  </div>
                  <p className="mt-1.5 text-xs text-slate-500">
                    ID: <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono font-semibold text-slate-700">{a.appointment_code}</span>{' '}
                    • Fee: <strong>${Number(a.consultation_fee).toFixed(0)}</strong> • Reason: {a.reason}
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-3">
                  <div className="rounded-xl bg-slate-50 px-3.5 py-2 text-right text-xs">
                    <p className="font-bold text-slate-800">{a.appointment_date}</p>
                    <p className="text-slate-500">{a.appointment_time_12h}</p>
                  </div>

                  {tab === 'upcoming' && a.appointment_status === 'Booked' && (
                    <div className="flex gap-2">
                      <button
                        onClick={() => setRescheduleTarget(a)}
                        className="btn-secondary py-2 text-xs"
                      >
                        <CalendarClock className="h-3.5 w-3.5" /> Reschedule
                      </button>
                      <button
                        onClick={() => handleCancel(a)}
                        className="btn-danger text-xs"
                      >
                        <XCircle className="h-3.5 w-3.5" /> Cancel
                      </button>
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {rescheduleTarget && (
        <RescheduleModal
          appointment={rescheduleTarget}
          onClose={() => setRescheduleTarget(null)}
          onSuccess={(updated) => {
            setRescheduleTarget(null);
            setFeedback({
              message: `Rescheduled ${updated.appointment_code} to ${updated.appointment_date} at ${updated.appointment_time_12h}. Old slot released.`,
              type: 'success',
            });
            loadAppointments();
          }}
        />
      )}
    </Layout>
  );
}
