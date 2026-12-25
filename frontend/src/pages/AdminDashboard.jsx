import { useEffect, useState } from 'react';
import {
  BellRing,
  CalendarCheck2,
  CalendarClock,
  CalendarDays,
  CheckCircle2,
  Stethoscope,
  Users,
  XCircle,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import api, { getErrorMessage } from '../api/client';
import Layout from '../components/Layout';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import RescheduleModal from '../components/RescheduleModal';
import { PageHeader, Toast } from '../components/Feedback';

const STATUS_COLORS = {
  Booked: '#0B5FA5',
  'Checked In': '#0D9488',
  Completed: '#16A34A',
  Cancelled: '#DC2626',
  'No-show': '#D97706',
};
const ALL_STATUSES = ['Booked', 'Checked In', 'Completed', 'Cancelled', 'No-show'];

export default function AdminDashboard() {
  const [tab, setTab] = useState('analytics');
  const [metrics, setMetrics] = useState({
    total_patients: 0,
    total_doctors: 0,
    total_appointments: 0,
    today_appointments: 0,
    completed_appointments: 0,
    cancelled_appointments: 0,
  });
  const [reports, setReports] = useState({ daily: [], doctor_wise: [], status_dist: [], monthly_trends: [] });
  const [appointments, setAppointments] = useState([]);
  const [doctors, setDoctors] = useState([]);
  const [patients, setPatients] = useState([]);
  const [users, setUsers] = useState([]);
  const [logs, setLogs] = useState([]);
  const [statusFilter, setStatusFilter] = useState('All');
  const [rescheduleTarget, setRescheduleTarget] = useState(null);
  const [feedback, setFeedback] = useState({ message: '', type: 'success' });

  const [newDoc, setNewDoc] = useState({
    full_name: '',
    email: '',
    phone: '',
    password: '',
    specialization: '',
    experience: 5,
    consultation_fee: 120,
    qualification: 'MD',
    bio: '',
  });
  const [editDoc, setEditDoc] = useState(null);

  const loadAll = async () => {
    try {
      const [mRes, rRes, aRes, dRes, pRes, uRes, lRes] = await Promise.all([
        api.get('/api/admin/metrics'),
        api.get('/api/admin/reports'),
        api.get('/api/appointments', { params: { status: statusFilter } }),
        api.get('/api/doctors', { params: { active_only: false, include_next_date: false } }),
        api.get('/api/admin/patients'),
        api.get('/api/admin/users'),
        api.get('/api/admin/audit-logs'),
      ]);
      setMetrics(mRes.data);
      setReports(rRes.data);
      setAppointments(aRes.data.appointments || []);
      const docList = dRes.data.doctors || [];
      setDoctors(docList);
      if (!editDoc && docList.length > 0) setEditDoc({ ...docList[0] });
      setPatients(pRes.data.patients || []);
      setUsers(uRes.data.users || []);
      setLogs(lRes.data.logs || []);
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    }
  };

  useEffect(() => {
    loadAll();
  }, [statusFilter]);

  const handleStatusUpdate = async (apptId, status) => {
    try {
      await api.patch(`/api/appointments/${apptId}/status`, { status });
      setFeedback({ message: `Status updated to "${status}".`, type: 'success' });
      loadAll();
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    }
  };

  const handleCancelAppt = async (appt) => {
    try {
      await api.post(`/api/appointments/${appt.appointment_id}/cancel`);
      setFeedback({ message: `Cancelled ${appt.appointment_code}. Slot released.`, type: 'success' });
      loadAll();
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    }
  };

  const handleSendReminders = async () => {
    try {
      const { data } = await api.post('/api/appointments/reminders', { days_ahead: 2 });
      setFeedback({ message: `Sent ${data.sent} reminder notification(s).`, type: 'success' });
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    }
  };

  const handleAddDoctor = async (e) => {
    e.preventDefault();
    try {
      await api.post('/api/admin/doctors', {
        ...newDoc,
        experience: Number(newDoc.experience),
        consultation_fee: Number(newDoc.consultation_fee),
      });
      setFeedback({ message: `Added ${newDoc.full_name} successfully.`, type: 'success' });
      setNewDoc({
        full_name: '',
        email: '',
        phone: '',
        password: '',
        specialization: '',
        experience: 5,
        consultation_fee: 120,
        qualification: 'MD',
        bio: '',
      });
      loadAll();
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    }
  };

  const handleUpdateDoctor = async (e) => {
    e.preventDefault();
    if (!editDoc) return;
    try {
      await api.put(`/api/admin/doctors/${editDoc.doctor_id}`, {
        full_name: editDoc.full_name,
        phone: editDoc.phone,
        specialization: editDoc.specialization,
        experience: Number(editDoc.experience),
        consultation_fee: Number(editDoc.consultation_fee),
        qualification: editDoc.qualification,
        bio: editDoc.bio,
        active_status: Boolean(editDoc.active_status),
      });
      setFeedback({ message: `Updated ${editDoc.full_name}.`, type: 'success' });
      loadAll();
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    }
  };

  const handleUserAccess = async (u, nextActive, nextRole) => {
    try {
      await api.patch(`/api/admin/users/${u.user_id}/access`, {
        is_active: nextActive,
        role: nextRole,
      });
      setFeedback({ message: `Updated access for ${u.email}.`, type: 'success' });
      loadAll();
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    }
  };

  return (
    <Layout>
      <PageHeader
        title="Hospital Administrator Dashboard"
        subtitle="Monitor operations, check in patients, manage doctors & user access, and inspect audit logs."
        action={
          <button onClick={handleSendReminders} className="btn-primary">
            <BellRing className="h-4 w-4" /> Send Reminders (48h)
          </button>
        }
      />

      <Toast
        message={feedback.message}
        type={feedback.type}
        onClose={() => setFeedback({ message: '', type: 'success' })}
      />

      {/* 6 Required KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <MetricCard label="Total Registered Patients" value={metrics.total_patients} note="Active accounts" accent="teal" icon={Users} />
        <MetricCard label="Total Doctors" value={metrics.total_doctors} note="Specialists on roster" accent="blue" icon={Stethoscope} />
        <MetricCard label="Total Appointments" value={metrics.total_appointments} note="All-time bookings" accent="slate" icon={CalendarDays} />
        <MetricCard label="Today's Appointments" value={metrics.today_appointments} note="Daily clinic load" accent="amber" icon={CalendarClock} />
        <MetricCard label="Completed Appointments" value={metrics.completed_appointments} note="Finished visits" accent="green" icon={CalendarCheck2} />
        <MetricCard label="Cancelled Appointments" value={metrics.cancelled_appointments} note="Released slots" accent="red" icon={XCircle} />
      </div>

      {/* Tabs */}
      <div className="mt-6 mb-5 flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {[
          { id: 'analytics', label: 'Analytics Overview' },
          { id: 'appointments', label: `Appointments (${appointments.length})` },
          { id: 'doctors', label: `Manage Doctors (${doctors.length})` },
          { id: 'patients', label: `Patients (${patients.length})` },
          { id: 'users', label: `User Access (${users.length})` },
          { id: 'logs', label: 'Audit Logs' },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`rounded-xl px-4 py-2 text-xs font-bold transition ${
              tab === t.id
                ? 'bg-[#0B5FA5] text-white shadow-sm'
                : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'analytics' && (
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="card p-5">
            <h3 className="mb-3 text-sm font-bold text-[#0B3B66]">Appointment Status Distribution</h3>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={reports.status_dist} dataKey="Count" nameKey="Status" innerRadius={55} outerRadius={95} paddingAngle={3}>
                    {reports.status_dist.map((entry) => (
                      <Cell key={entry.Status} fill={STATUS_COLORS[entry.Status] || '#0B5FA5'} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="card p-5">
            <h3 className="mb-3 text-sm font-bold text-[#0B3B66]">Doctor-Wise Appointment Volume</h3>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={reports.doctor_wise}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="Doctor Name" tick={{ fontSize: 10 }} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="Total" fill="#0B5FA5" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="card p-5">
            <h3 className="mb-3 text-sm font-bold text-[#0B3B66]">Monthly Booking Trends</h3>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={reports.monthly_trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="Month" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="Total" stroke="#0B5FA5" strokeWidth={2.5} />
                  <Line type="monotone" dataKey="Completed" stroke="#16A34A" strokeWidth={2.5} />
                  <Line type="monotone" dataKey="Cancelled" stroke="#DC2626" strokeWidth={2.5} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="card p-5">
            <h3 className="mb-3 text-sm font-bold text-[#0B3B66]">Recent Daily Appointment Load</h3>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={reports.daily.slice(-14)}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="Date" tick={{ fontSize: 10 }} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="Total" fill="#0D9488" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {tab === 'appointments' && (
        <div className="space-y-4">
          <div className="flex justify-end">
            <select
              className="input-field w-48"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              {['All', ...ALL_STATUSES].map((s) => (
                <option key={s} value={s}>
                  {s === 'All' ? 'All Statuses' : s}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-3">
            {appointments.map((a) => (
              <div key={a.appointment_id} className="card flex flex-col gap-3 p-4 lg:flex-row lg:items-center lg:justify-between">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-bold text-[#0B3B66]">{a.patient_name}</span>
                    <span className="text-slate-400">→</span>
                    <span className="font-semibold text-slate-800">{a.doctor_name}</span>
                    <StatusBadge status={a.appointment_status} />
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono font-semibold text-slate-600">{a.appointment_code}</span>{' '}
                    • {a.specialization} • {a.appointment_date} at {a.appointment_time_12h}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  {a.appointment_status === 'Booked' && (
                    <button
                      onClick={() => handleStatusUpdate(a.appointment_id, 'Checked In')}
                      className="inline-flex items-center gap-1 rounded-xl bg-teal-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-700"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" /> Check In
                    </button>
                  )}
                  <select
                    className="input-field w-32 py-1.5 text-xs font-semibold"
                    value={a.appointment_status}
                    onChange={(e) => handleStatusUpdate(a.appointment_id, e.target.value)}
                  >
                    {ALL_STATUSES.map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                  {['Booked', 'Checked In'].includes(a.appointment_status) && (
                    <>
                      <button onClick={() => setRescheduleTarget(a)} className="btn-secondary py-1.5 text-xs">
                        Move
                      </button>
                      <button onClick={() => handleCancelAppt(a)} className="btn-danger py-1.5 text-xs">
                        Cancel
                      </button>
                    </>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === 'doctors' && (
        <div className="grid gap-6 lg:grid-cols-2">
          <form onSubmit={handleAddDoctor} className="card space-y-3 p-5">
            <h3 className="text-base font-bold text-[#0B3B66]">Add New Doctor</h3>
            <input className="input-field" placeholder="Full Name *" value={newDoc.full_name} onChange={(e) => setNewDoc({ ...newDoc, full_name: e.target.value })} required />
            <div className="grid gap-3 sm:grid-cols-2">
              <input type="email" className="input-field" placeholder="Email *" value={newDoc.email} onChange={(e) => setNewDoc({ ...newDoc, email: e.target.value })} required />
              <input className="input-field" placeholder="Phone *" value={newDoc.phone} onChange={(e) => setNewDoc({ ...newDoc, phone: e.target.value })} required />
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <input type="password" className="input-field" placeholder="Temp Password *" value={newDoc.password} onChange={(e) => setNewDoc({ ...newDoc, password: e.target.value })} required />
              <input className="input-field" placeholder="Specialization *" value={newDoc.specialization} onChange={(e) => setNewDoc({ ...newDoc, specialization: e.target.value })} required />
            </div>
            <div className="grid gap-3 sm:grid-cols-3">
              <input type="number" className="input-field" placeholder="Exp (yrs)" min={0} value={newDoc.experience} onChange={(e) => setNewDoc({ ...newDoc, experience: e.target.value })} />
              <input type="number" className="input-field" placeholder="Fee ($)" min={0} value={newDoc.consultation_fee} onChange={(e) => setNewDoc({ ...newDoc, consultation_fee: e.target.value })} />
              <input className="input-field" placeholder="Qualification" value={newDoc.qualification} onChange={(e) => setNewDoc({ ...newDoc, qualification: e.target.value })} />
            </div>
            <textarea className="input-field" rows={2} placeholder="Short Bio" value={newDoc.bio} onChange={(e) => setNewDoc({ ...newDoc, bio: e.target.value })} />
            <button type="submit" className="btn-primary w-full">Add Doctor</button>
          </form>

          <div className="card space-y-3 p-5">
            <h3 className="text-base font-bold text-[#0B3B66]">Update Doctor Information</h3>
            <select
              className="input-field"
              value={editDoc?.doctor_id || ''}
              onChange={(e) => {
                const found = doctors.find((d) => d.doctor_id === Number(e.target.value));
                setEditDoc(found ? { ...found } : null);
              }}
            >
              {doctors.map((d) => (
                <option key={d.doctor_id} value={d.doctor_id}>
                  {d.full_name} ({d.specialization})
                </option>
              ))}
            </select>
            {editDoc && (
              <form onSubmit={handleUpdateDoctor} className="space-y-3">
                <input className="input-field" value={editDoc.full_name} onChange={(e) => setEditDoc({ ...editDoc, full_name: e.target.value })} required />
                <div className="grid gap-3 sm:grid-cols-2">
                  <input className="input-field" value={editDoc.phone} onChange={(e) => setEditDoc({ ...editDoc, phone: e.target.value })} required />
                  <input className="input-field" value={editDoc.specialization} onChange={(e) => setEditDoc({ ...editDoc, specialization: e.target.value })} required />
                </div>
                <div className="grid gap-3 sm:grid-cols-3">
                  <input type="number" className="input-field" min={0} value={editDoc.experience} onChange={(e) => setEditDoc({ ...editDoc, experience: e.target.value })} />
                  <input type="number" className="input-field" min={0} value={editDoc.consultation_fee} onChange={(e) => setEditDoc({ ...editDoc, consultation_fee: e.target.value })} />
                  <input className="input-field" value={editDoc.qualification} onChange={(e) => setEditDoc({ ...editDoc, qualification: e.target.value })} />
                </div>
                <textarea className="input-field" rows={2} value={editDoc.bio} onChange={(e) => setEditDoc({ ...editDoc, bio: e.target.value })} />
                <label className="flex items-center gap-2 text-sm font-medium text-slate-700">
                  <input
                    type="checkbox"
                    checked={Boolean(editDoc.active_status)}
                    onChange={(e) => setEditDoc({ ...editDoc, active_status: e.target.checked })}
                    className="h-4 w-4 accent-[#0D9488]"
                  />
                  Active Status
                </label>
                <button type="submit" className="btn-primary w-full">Save Doctor Changes</button>
              </form>
            )}
          </div>
        </div>
      )}

      {tab === 'patients' && (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">ID</th>
                  <th className="px-4 py-3">Full Name</th>
                  <th className="px-4 py-3">Email</th>
                  <th className="px-4 py-3">Phone</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {patients.map((p) => (
                  <tr key={p.user_id}>
                    <td className="px-4 py-3 font-mono text-xs text-slate-500">#{p.user_id}</td>
                    <td className="px-4 py-3 font-semibold text-slate-800">{p.full_name}</td>
                    <td className="px-4 py-3 text-slate-600">{p.email}</td>
                    <td className="px-4 py-3 text-slate-600">{p.phone}</td>
                    <td className="px-4 py-3">
                      <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${p.is_active ? 'bg-emerald-50 text-emerald-700' : 'bg-red-50 text-red-700'}`}>
                        {p.is_active ? 'Active' : 'Deactivated'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'users' && (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">User</th>
                  <th className="px-4 py-3">Email</th>
                  <th className="px-4 py-3">Role</th>
                  <th className="px-4 py-3">Access</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {users.map((u) => (
                  <tr key={u.user_id}>
                    <td className="px-4 py-3 font-semibold text-slate-800">{u.full_name}</td>
                    <td className="px-4 py-3 text-slate-600">{u.email}</td>
                    <td className="px-4 py-3">
                      <select
                        className="input-field w-32 py-1.5 text-xs"
                        value={u.role}
                        onChange={(e) => handleUserAccess(u, u.is_active, e.target.value)}
                      >
                        <option value="patient">patient</option>
                        <option value="doctor">doctor</option>
                        <option value="admin">admin</option>
                      </select>
                    </td>
                    <td className="px-4 py-3">
                      <button
                        onClick={() => handleUserAccess(u, !u.is_active, u.role)}
                        className={`rounded-lg border px-3 py-1 text-xs font-semibold ${
                          u.is_active
                            ? 'border-emerald-200 bg-emerald-50 text-emerald-700 hover:bg-emerald-100'
                            : 'border-red-200 bg-red-50 text-red-700 hover:bg-red-100'
                        }`}
                      >
                        {u.is_active ? 'Active (Disable)' : 'Inactive (Enable)'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'logs' && (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Timestamp (UTC)</th>
                  <th className="px-4 py-3">Actor</th>
                  <th className="px-4 py-3">Appointment</th>
                  <th className="px-4 py-3">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {logs.map((lg) => (
                  <tr key={lg.log_id}>
                    <td className="whitespace-nowrap px-4 py-2.5 font-mono text-slate-500">
                      {lg.timestamp.replace('T', ' ').slice(0, 19)}
                    </td>
                    <td className="whitespace-nowrap px-4 py-2.5 font-semibold text-slate-700">
                      {lg.actor_name} {lg.actor_role ? `(${lg.actor_role})` : ''}
                    </td>
                    <td className="whitespace-nowrap px-4 py-2.5 font-mono text-sky-700">
                      {lg.appointment_code || '-'}
                    </td>
                    <td className="px-4 py-2.5 text-slate-600">{lg.action}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {rescheduleTarget && (
        <RescheduleModal
          appointment={rescheduleTarget}
          onClose={() => setRescheduleTarget(null)}
          onSuccess={() => {
            setRescheduleTarget(null);
            setFeedback({ message: 'Appointment rescheduled successfully.', type: 'success' });
            loadAll();
          }}
        />
      )}
    </Layout>
  );
}
