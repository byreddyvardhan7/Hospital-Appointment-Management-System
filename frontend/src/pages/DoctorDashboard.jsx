import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { BellRing, CalendarCheck2, CalendarClock, Clock, ShieldAlert } from 'lucide-react';
import api, { getErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import Layout from '../components/Layout';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import AppointmentCalendar from '../components/AppointmentCalendar';
import { EmptyState, PageHeader, Toast } from '../components/Feedback';

const STATUSES = ['Booked', 'Checked In', 'Completed', 'Cancelled', 'No-show'];

function todayISO() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

export default function DoctorDashboard() {
  const { user } = useAuth();
  const [appointments, setAppointments] = useState([]);
  const [blockedCount, setBlockedCount] = useState(0);
  const [tab, setTab] = useState('today');
  const [loading, setLoading] = useState(true);
  const [feedback, setFeedback] = useState({ message: '', type: 'success' });

  const loadData = async () => {
    setLoading(true);
    try {
      const [aRes, avRes] = await Promise.all([
        api.get('/api/appointments/doctor'),
        user?.doctor_id
          ? api.get(`/api/doctors/${user.doctor_id}/availability`)
          : Promise.resolve({ data: { records: [] } }),
      ]);
      setAppointments(aRes.data.appointments || []);
      const blocked = (avRes.data.records || []).filter((r) => r.availability_status === 'Blocked').length;
      setBlockedCount(blocked);
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [user?.doctor_id]);

  const handleStatusChange = async (appt, newStatus) => {
    try {
      await api.patch(`/api/appointments/${appt.appointment_id}/status`, { status: newStatus });
      setFeedback({ message: `Updated ${appt.appointment_code} to "${newStatus}".`, type: 'success' });
      loadData();
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    }
  };

  const handleSendReminders = async () => {
    try {
      const { data } = await api.post('/api/appointments/reminders', { days_ahead: 2 });
      setFeedback({ message: `Sent ${data.sent} reminder notification(s) for upcoming visits.`, type: 'success' });
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    }
  };

  const today = todayISO();
  const todays = appointments.filter((a) => a.appointment_date === today);
  const upcoming = appointments.filter(
    (a) => a.appointment_date > today && ['Booked', 'Checked In'].includes(a.appointment_status)
  );
  const completed = appointments.filter((a) => a.appointment_status === 'Completed');

  const renderRows = (list, emptyTitle) => {
    if (list.length === 0) {
      return <EmptyState title={emptyTitle} description="Your schedule will appear here automatically." />;
    }
    return (
      <div className="space-y-3">
        {list.map((a) => (
          <div key={a.appointment_id} className="card flex flex-col gap-3 p-4 md:flex-row md:items-center md:justify-between">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <p className="font-bold text-[#0B3B66]">{a.patient_name}</p>
                <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-slate-600">
                  {a.appointment_code}
                </span>
                <StatusBadge status={a.appointment_status} />
              </div>
              <p className="mt-1 text-xs text-slate-500">
                Phone: {a.patient_phone} • Reason: {a.reason}
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <div className="text-right text-xs">
                <p className="font-bold text-slate-800">{a.appointment_date}</p>
                <p className="text-slate-500">{a.appointment_time_12h}</p>
              </div>
              <select
                className="input-field w-36 py-2 text-xs font-semibold"
                value={a.appointment_status}
                onChange={(e) => handleStatusChange(a, e.target.value)}
              >
                {STATUSES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
          </div>
        ))}
      </div>
    );
  };

  return (
    <Layout>
      <PageHeader
        title={`Doctor Dashboard — ${user?.full_name}`}
        subtitle="Manage today's queue, inspect your calendar, and update visit statuses."
        action={
          <div className="flex flex-wrap gap-2">
            <button onClick={handleSendReminders} className="btn-secondary">
              <BellRing className="h-4 w-4" /> Send Reminders
            </button>
            <Link to="/availability" className="btn-primary">
              <Clock className="h-4 w-4" /> Manage Availability
            </Link>
          </div>
        }
      />

      <Toast
        message={feedback.message}
        type={feedback.type}
        onClose={() => setFeedback({ message: '', type: 'success' })}
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard label="Today's Appointments" value={todays.length} note={today} accent="blue" icon={CalendarClock} />
        <MetricCard label="Upcoming Visits" value={upcoming.length} note="Future scheduled" accent="teal" icon={Clock} />
        <MetricCard label="Completed Visits" value={completed.length} note="Total finished" accent="green" icon={CalendarCheck2} />
        <MetricCard label="Blocked Windows" value={blockedCount} note="Leave dates" accent="amber" icon={ShieldAlert} />
      </div>

      <div className="mt-6 mb-4 flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {[
          { id: 'today', label: `Today's Queue (${todays.length})` },
          { id: 'upcoming', label: `Upcoming (${upcoming.length})` },
          { id: 'completed', label: `Completed (${completed.length})` },
          { id: 'calendar', label: 'Calendar View' },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`rounded-xl px-4 py-2 text-xs font-bold transition ${
              tab === t.id
                ? 'bg-[#0B5FA5] text-white shadow-sm'
                : 'bg-white text-slate-600 border border-slate-200 hover:bg-slate-50'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="card p-10 text-center text-sm text-slate-500">Loading your schedule...</div>
      ) : tab === 'today' ? (
        renderRows(todays, 'No appointments scheduled for today')
      ) : tab === 'upcoming' ? (
        renderRows(upcoming, 'No upcoming appointments')
      ) : tab === 'completed' ? (
        renderRows(completed, 'No completed appointments yet')
      ) : (
        <AppointmentCalendar appointments={appointments} title="My Appointment Calendar" />
      )}
    </Layout>
  );
}
