import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { CalendarCheck2, CalendarClock, CalendarDays, Stethoscope, XCircle } from 'lucide-react';
import api from '../api/client';
import { useAuth } from '../context/AuthContext';
import Layout from '../components/Layout';
import MetricCard from '../components/MetricCard';
import DoctorCard from '../components/DoctorCard';
import StatusBadge from '../components/StatusBadge';
import { EmptyState, PageHeader } from '../components/Feedback';

function todayISO() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

export default function PatientDashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [metrics, setMetrics] = useState({ upcoming: 0, completed: 0, cancelled: 0, total: 0 });
  const [appointments, setAppointments] = useState([]);
  const [doctors, setDoctors] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get('/api/patient/metrics'),
      api.get('/api/appointments/mine'),
      api.get('/api/doctors'),
    ])
      .then(([mRes, aRes, dRes]) => {
        setMetrics(mRes.data);
        setAppointments(aRes.data.appointments || []);
        setDoctors(dRes.data.doctors || []);
      })
      .finally(() => setLoading(false));
  }, []);

  const today = todayISO();
  const upcoming = appointments
    .filter((a) => ['Booked', 'Checked In'].includes(a.appointment_status) && a.appointment_date >= today)
    .sort((a, b) => `${a.appointment_date} ${a.appointment_time}`.localeCompare(`${b.appointment_date} ${b.appointment_time}`));

  return (
    <Layout>
      <PageHeader
        title={`Welcome, ${user?.full_name}`}
        subtitle="Track upcoming appointments, explore specialists, and manage your healthcare schedule."
        action={
          <Link to="/book" className="btn-primary">
            <CalendarCheck2 className="h-4 w-4" /> Quick Book Appointment
          </Link>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard label="Upcoming Visits" value={metrics.upcoming} note="Booked or checked in" accent="blue" icon={CalendarClock} />
        <MetricCard label="Completed Visits" value={metrics.completed} note="Past consultations" accent="green" icon={CalendarCheck2} />
        <MetricCard label="Cancelled" value={metrics.cancelled} note="Released slots" accent="red" icon={XCircle} />
        <MetricCard label="Available Doctors" value={doctors.length} note="Ready for booking" accent="teal" icon={Stethoscope} />
      </div>

      <section className="mt-8">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-lg font-bold text-[#0B3B66]">Upcoming Appointments</h2>
          <Link to="/appointments" className="text-xs font-bold text-[#0B5FA5] hover:underline">
            Manage all →
          </Link>
        </div>
        {loading ? (
          <div className="card p-8 text-center text-sm text-slate-500">Loading your appointments...</div>
        ) : upcoming.length === 0 ? (
          <EmptyState
            icon={CalendarDays}
            title="No upcoming appointments"
            description="Schedule your next visit with one of our verified specialists."
            action={
              <Link to="/book" className="btn-primary">
                Book Appointment
              </Link>
            }
          />
        ) : (
          <div className="space-y-3">
            {upcoming.slice(0, 5).map((a) => (
              <div key={a.appointment_id} className="card flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <p className="font-bold text-[#0B3B66]">
                    {a.doctor_name}{' '}
                    <span className="text-sm font-medium text-teal-700">• {a.specialization}</span>
                  </p>
                  <p className="mt-0.5 text-xs text-slate-500">
                    <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono font-semibold text-slate-700">
                      {a.appointment_code}
                    </span>{' '}
                    | {a.reason}
                  </p>
                </div>
                <div className="flex items-center gap-4">
                  <div className="text-right text-xs">
                    <p className="font-bold text-slate-800">{a.appointment_date}</p>
                    <p className="text-slate-500">{a.appointment_time_12h}</p>
                  </div>
                  <StatusBadge status={a.appointment_status} />
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="mt-8">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-lg font-bold text-[#0B3B66]">Available Specialists</h2>
          <Link to="/doctors" className="text-xs font-bold text-[#0B5FA5] hover:underline">
            View full directory →
          </Link>
        </div>
        <div className="grid gap-5 md:grid-cols-2">
          {doctors.slice(0, 4).map((doc) => (
            <DoctorCard
              key={doc.doctor_id}
              doctor={doc}
              onBook={(d) => navigate(`/book?doctor=${d.doctor_id}`)}
            />
          ))}
        </div>
      </section>
    </Layout>
  );
}
