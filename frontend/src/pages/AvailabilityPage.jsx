import { useEffect, useState } from 'react';
import { CalendarOff, CalendarPlus, Repeat, Trash2 } from 'lucide-react';
import api, { getErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import Layout from '../components/Layout';
import { PageHeader, Toast } from '../components/Feedback';

const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

function todayISO(offsetDays = 0) {
  const d = new Date();
  d.setDate(d.getDate() + offsetDays);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

export default function AvailabilityPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';

  const [doctors, setDoctors] = useState([]);
  const [doctorId, setDoctorId] = useState(user?.doctor_id || null);
  const [records, setRecords] = useState([]);
  const [feedback, setFeedback] = useState({ message: '', type: 'success' });

  const [winForm, setWinForm] = useState({
    available_date: todayISO(1),
    start_time: '09:00',
    end_time: '12:30',
    slot_duration: 30,
    note: 'Clinic Hours',
  });

  const [blockForm, setBlockForm] = useState({
    block_date: todayISO(2),
    full_day: true,
    start_time: '09:00',
    end_time: '13:00',
    reason: 'Doctor leave / unavailable',
  });

  const [recForm, setRecForm] = useState({
    start_date: todayISO(0),
    end_date: todayISO(14),
    weekdays: [0, 1, 2, 3, 4],
    start_time: '09:00',
    end_time: '17:00',
    slot_duration: 30,
  });

  useEffect(() => {
    if (isAdmin) {
      api.get('/api/doctors', { params: { active_only: false, include_next_date: false } }).then((r) => {
        const list = r.data.doctors || [];
        setDoctors(list);
        if (!doctorId && list.length > 0) setDoctorId(list[0].doctor_id);
      });
    }
  }, [isAdmin]);

  const loadRecords = async (id) => {
    if (!id) return;
    try {
      const { data } = await api.get(`/api/doctors/${id}/availability`);
      setRecords(data.records || []);
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    }
  };

  useEffect(() => {
    loadRecords(doctorId);
  }, [doctorId]);

  const handleAddWindow = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/api/doctors/${doctorId}/availability`, {
        ...winForm,
        slot_duration: Number(winForm.slot_duration),
      });
      setFeedback({ message: 'Availability window added.', type: 'success' });
      loadRecords(doctorId);
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    }
  };

  const handleBlockDate = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/api/doctors/${doctorId}/availability/block`, {
        block_date: blockForm.block_date,
        start_time: blockForm.full_day ? '00:00' : blockForm.start_time,
        end_time: blockForm.full_day ? '23:59' : blockForm.end_time,
        reason: blockForm.reason,
      });
      setFeedback({
        message: `Blocked ${blockForm.block_date}. No slots will be offered for that period.`,
        type: 'success',
      });
      loadRecords(doctorId);
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    }
  };

  const handleRecurring = async (e) => {
    e.preventDefault();
    try {
      const { data } = await api.post(`/api/doctors/${doctorId}/availability/recurring`, {
        ...recForm,
        slot_duration: Number(recForm.slot_duration),
      });
      setFeedback({ message: `Added ${data.created} recurring schedule window(s).`, type: 'success' });
      loadRecords(doctorId);
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.delete(`/api/doctors/availability/${id}`);
      setFeedback({ message: 'Schedule record removed.', type: 'success' });
      loadRecords(doctorId);
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    }
  };

  const toggleWeekday = (idx) => {
    setRecForm((prev) => ({
      ...prev,
      weekdays: prev.weekdays.includes(idx)
        ? prev.weekdays.filter((d) => d !== idx)
        : [...prev.weekdays, idx].sort(),
    }));
  };

  return (
    <Layout>
      <PageHeader
        title="Doctor Availability Management"
        subtitle="Configure working clinic hours, apply recurring schedules, and block leave dates."
      />

      <Toast
        message={feedback.message}
        type={feedback.type}
        onClose={() => setFeedback({ message: '', type: 'success' })}
      />

      {isAdmin && (
        <div className="card mb-6 p-4">
          <label className="label-text">Select Doctor</label>
          <select
            className="input-field max-w-md"
            value={doctorId || ''}
            onChange={(e) => setDoctorId(Number(e.target.value))}
          >
            {doctors.map((d) => (
              <option key={d.doctor_id} value={d.doctor_id}>
                {d.full_name} ({d.specialization})
              </option>
            ))}
          </select>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <form onSubmit={handleAddWindow} className="card space-y-4 p-5">
          <div className="flex items-center gap-2 text-[#0B3B66]">
            <CalendarPlus className="h-5 w-5 text-[#0D9488]" />
            <h3 className="text-base font-bold">Add Available Window</h3>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="label-text">Date</label>
              <input
                type="date"
                className="input-field"
                min={todayISO()}
                value={winForm.available_date}
                onChange={(e) => setWinForm({ ...winForm, available_date: e.target.value })}
                required
              />
            </div>
            <div>
              <label className="label-text">Slot Duration (min)</label>
              <select
                className="input-field"
                value={winForm.slot_duration}
                onChange={(e) => setWinForm({ ...winForm, slot_duration: e.target.value })}
              >
                {[15, 20, 30, 45, 60].map((m) => (
                  <option key={m} value={m}>
                    {m} minutes
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="label-text">Start Time (HH:MM)</label>
              <input
                className="input-field"
                value={winForm.start_time}
                onChange={(e) => setWinForm({ ...winForm, start_time: e.target.value })}
                required
              />
            </div>
            <div>
              <label className="label-text">End Time (HH:MM)</label>
              <input
                className="input-field"
                value={winForm.end_time}
                onChange={(e) => setWinForm({ ...winForm, end_time: e.target.value })}
                required
              />
            </div>
          </div>
          <div>
            <label className="label-text">Label / Note</label>
            <input
              className="input-field"
              value={winForm.note}
              onChange={(e) => setWinForm({ ...winForm, note: e.target.value })}
            />
          </div>
          <button type="submit" className="btn-primary w-full">
            Add Window
          </button>
        </form>

        <form onSubmit={handleBlockDate} className="card space-y-4 p-5">
          <div className="flex items-center gap-2 text-[#0B3B66]">
            <CalendarOff className="h-5 w-5 text-red-600" />
            <h3 className="text-base font-bold">Block Unavailable Date / Leave</h3>
          </div>
          <div>
            <label className="label-text">Leave / Blocked Date</label>
            <input
              type="date"
              className="input-field"
              min={todayISO()}
              value={blockForm.block_date}
              onChange={(e) => setBlockForm({ ...blockForm, block_date: e.target.value })}
              required
            />
          </div>
          <label className="flex items-center gap-2 text-sm font-medium text-slate-700">
            <input
              type="checkbox"
              checked={blockForm.full_day}
              onChange={(e) => setBlockForm({ ...blockForm, full_day: e.target.checked })}
              className="h-4 w-4 accent-[#0D9488]"
            />
            Block full day (00:00 – 23:59)
          </label>
          {!blockForm.full_day && (
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="label-text">From (HH:MM)</label>
                <input
                  className="input-field"
                  value={blockForm.start_time}
                  onChange={(e) => setBlockForm({ ...blockForm, start_time: e.target.value })}
                />
              </div>
              <div>
                <label className="label-text">To (HH:MM)</label>
                <input
                  className="input-field"
                  value={blockForm.end_time}
                  onChange={(e) => setBlockForm({ ...blockForm, end_time: e.target.value })}
                />
              </div>
            </div>
          )}
          <div>
            <label className="label-text">Reason</label>
            <input
              className="input-field"
              value={blockForm.reason}
              onChange={(e) => setBlockForm({ ...blockForm, reason: e.target.value })}
            />
          </div>
          <button type="submit" className="btn-danger w-full py-2.5">
            Block Date / Range
          </button>
        </form>
      </div>

      {/* Recurring Schedule */}
      <form onSubmit={handleRecurring} className="card mt-6 space-y-4 p-5">
        <div className="flex items-center gap-2 text-[#0B3B66]">
          <Repeat className="h-5 w-5 text-[#0B5FA5]" />
          <h3 className="text-base font-bold">Bulk-Add Recurring Weekly Schedule</h3>
        </div>
        <div className="grid gap-3 sm:grid-cols-5">
          <div>
            <label className="label-text">From Date</label>
            <input
              type="date"
              className="input-field"
              min={todayISO()}
              value={recForm.start_date}
              onChange={(e) => setRecForm({ ...recForm, start_date: e.target.value })}
            />
          </div>
          <div>
            <label className="label-text">To Date</label>
            <input
              type="date"
              className="input-field"
              min={todayISO()}
              value={recForm.end_date}
              onChange={(e) => setRecForm({ ...recForm, end_date: e.target.value })}
            />
          </div>
          <div>
            <label className="label-text">Start</label>
            <input
              className="input-field"
              value={recForm.start_time}
              onChange={(e) => setRecForm({ ...recForm, start_time: e.target.value })}
            />
          </div>
          <div>
            <label className="label-text">End</label>
            <input
              className="input-field"
              value={recForm.end_time}
              onChange={(e) => setRecForm({ ...recForm, end_time: e.target.value })}
            />
          </div>
          <div>
            <label className="label-text">Slot (min)</label>
            <select
              className="input-field"
              value={recForm.slot_duration}
              onChange={(e) => setRecForm({ ...recForm, slot_duration: e.target.value })}
            >
              {[15, 20, 30, 45, 60].map((m) => (
                <option key={m} value={m}>
                  {m} min
                </option>
              ))}
            </select>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          {WEEKDAYS.map((day, idx) => (
            <button
              type="button"
              key={day}
              onClick={() => toggleWeekday(idx)}
              className={`rounded-lg border px-3 py-1.5 text-xs font-bold transition ${
                recForm.weekdays.includes(idx)
                  ? 'border-[#0B5FA5] bg-[#0B5FA5] text-white'
                  : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
              }`}
            >
              {day}
            </button>
          ))}
        </div>
        <button type="submit" className="btn-secondary">
          Apply Recurring Schedule
        </button>
      </form>

      {/* Upcoming Schedule Table */}
      <div className="card mt-6 overflow-hidden">
        <div className="border-b border-slate-100 px-5 py-3.5">
          <h3 className="text-base font-bold text-[#0B3B66]">
            Upcoming Schedule Records ({records.length})
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Date</th>
                <th className="px-4 py-3">Window</th>
                <th className="px-4 py-3">Slot</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Note</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {records.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                    No upcoming availability windows configured.
                  </td>
                </tr>
              ) : (
                records.slice(0, 40).map((r) => (
                  <tr key={r.availability_id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3 font-semibold text-slate-800">{r.available_date}</td>
                    <td className="px-4 py-3 text-slate-600">
                      {r.start_time} – {r.end_time}
                    </td>
                    <td className="px-4 py-3 text-slate-600">{r.slot_duration} min</td>
                    <td className="px-4 py-3">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                          r.availability_status === 'Available'
                            ? 'bg-emerald-50 text-emerald-700'
                            : 'bg-red-50 text-red-700'
                        }`}
                      >
                        {r.availability_status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-slate-500">{r.note}</td>
                    <td className="px-4 py-3 text-right">
                      <button
                        onClick={() => handleDelete(r.availability_id)}
                        className="inline-flex items-center gap-1 rounded-lg border border-red-200 bg-red-50 px-2.5 py-1 text-xs font-semibold text-red-700 hover:bg-red-100"
                      >
                        <Trash2 className="h-3.5 w-3.5" /> Remove
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </Layout>
  );
}
