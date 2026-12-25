import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { CalendarCheck2, CheckCircle2, Clock } from 'lucide-react';
import api, { getErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import Layout from '../components/Layout';
import DoctorCard from '../components/DoctorCard';
import { PageHeader, Toast } from '../components/Feedback';

function todayISO() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

export default function BookAppointmentPage() {
  const { user } = useAuth();
  const [searchParams] = useSearchParams();
  const preselectedDoc = Number(searchParams.get('doctor')) || null;

  const [doctors, setDoctors] = useState([]);
  const [patients, setPatients] = useState([]);
  const [selectedDoctorId, setSelectedDoctorId] = useState(preselectedDoc);
  const [selectedPatientId, setSelectedPatientId] = useState('');
  const [date, setDate] = useState(todayISO());
  const [slots, setSlots] = useState([]);
  const [selectedSlot, setSelectedSlot] = useState('');
  const [reason, setReason] = useState('General Consultation');
  const [loadingSlots, setLoadingSlots] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [confirmation, setConfirmation] = useState(null);

  useEffect(() => {
    api.get('/api/doctors').then((r) => {
      const list = r.data.doctors || [];
      setDoctors(list);
      if (!selectedDoctorId && list.length > 0) {
        setSelectedDoctorId(preselectedDoc || list[0].doctor_id);
      }
    });
    if (user?.role === 'admin') {
      api.get('/api/admin/patients').then((r) => {
        const list = r.data.patients || [];
        setPatients(list);
        if (list.length > 0) setSelectedPatientId(String(list[0].user_id));
      });
    }
  }, [preselectedDoc, user?.role]);

  const loadSlots = async (docId, targetDate) => {
    if (!docId || !targetDate) return;
    setLoadingSlots(true);
    setSelectedSlot('');
    try {
      const { data } = await api.get(`/api/doctors/${docId}/slots`, {
        params: { date: targetDate },
      });
      setSlots(data.slots || []);
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to load slots.'));
      setSlots([]);
    } finally {
      setLoadingSlots(false);
    }
  };

  useEffect(() => {
    loadSlots(selectedDoctorId, date);
  }, [selectedDoctorId, date]);

  const currentDoctor = doctors.find((d) => d.doctor_id === Number(selectedDoctorId));

  const handleBook = async (e) => {
    e.preventDefault();
    if (!selectedSlot) {
      setError('Please select an available time slot.');
      return;
    }
    setError('');
    setSubmitting(true);
    try {
      const payload = {
        doctor_id: Number(selectedDoctorId),
        appointment_date: date,
        appointment_time: selectedSlot,
        reason,
      };
      if (user?.role === 'admin' && selectedPatientId) {
        payload.patient_id = Number(selectedPatientId);
      }
      const { data } = await api.post('/api/appointments', payload);
      setConfirmation(data);
      loadSlots(selectedDoctorId, date);
    } catch (err) {
      setError(getErrorMessage(err));
      loadSlots(selectedDoctorId, date);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Layout>
      <PageHeader
        title="Book Appointment"
        subtitle="Select a doctor, choose a date, pick an open slot, and confirm with instant conflict protection."
      />

      {confirmation && (
        <div className="mb-6 rounded-2xl border border-emerald-200 border-l-4 border-l-[#0D9488] bg-gradient-to-r from-emerald-50 to-teal-50 p-5 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <div className="flex items-center gap-2 text-emerald-800">
                <CheckCircle2 className="h-5 w-5" />
                <h3 className="text-lg font-bold">Appointment Confirmed!</h3>
              </div>
              <span className="mt-2 inline-block rounded-lg bg-[#0B4F8A] px-3 py-1 font-mono text-sm font-bold text-white">
                {confirmation.appointment_code}
              </span>
              <div className="mt-2 space-y-0.5 text-sm text-emerald-950">
                <p><strong>Doctor:</strong> {confirmation.doctor_name} ({confirmation.specialization})</p>
                <p><strong>Patient:</strong> {confirmation.patient_name}</p>
                <p><strong>Date & Time:</strong> {confirmation.appointment_date} at {confirmation.appointment_time_12h}</p>
                <p className="text-xs text-emerald-700">
                  Confirmation notification recorded in your Notifications Center.
                </p>
              </div>
            </div>
            <div className="flex gap-2">
              {user?.role === 'patient' && (
                <Link to="/appointments" className="btn-secondary">
                  View My Appointments
                </Link>
              )}
              <button onClick={() => setConfirmation(null)} className="btn-primary">
                Book Another
              </button>
            </div>
          </div>
        </div>
      )}

      <Toast message={error} type="error" onClose={() => setError('')} />

      <div className="grid gap-6 lg:grid-cols-3">
        <form onSubmit={handleBook} className="card space-y-5 p-6 lg:col-span-2">
          {user?.role === 'admin' && (
            <div>
              <label className="label-text">Select Patient (Admin Booking)</label>
              <select
                className="input-field"
                value={selectedPatientId}
                onChange={(e) => setSelectedPatientId(e.target.value)}
                required
              >
                {patients.map((p) => (
                  <option key={p.user_id} value={p.user_id}>
                    {p.full_name} ({p.email})
                  </option>
                ))}
              </select>
            </div>
          )}

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="label-text">1. Select Doctor</label>
              <select
                className="input-field"
                value={selectedDoctorId || ''}
                onChange={(e) => setSelectedDoctorId(Number(e.target.value))}
                required
              >
                {doctors.map((d) => (
                  <option key={d.doctor_id} value={d.doctor_id}>
                    {d.full_name} — {d.specialization} (${Number(d.consultation_fee).toFixed(0)})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="label-text">2. Select Date</label>
              <input
                type="date"
                className="input-field"
                value={date}
                min={todayISO()}
                onChange={(e) => setDate(e.target.value)}
                required
              />
            </div>
          </div>

          <div>
            <label className="label-text">3. Choose an Available Time Slot</label>
            {loadingSlots ? (
              <div className="flex items-center gap-2 py-4 text-sm text-slate-500">
                <Clock className="h-4 w-4 animate-spin" /> Checking live availability...
              </div>
            ) : slots.length === 0 ? (
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
                No open slots available for <strong>{date}</strong> (outside clinic hours, fully booked, past time, or blocked leave date).
                {currentDoctor?.next_available_date && currentDoctor.next_available_date !== date && (
                  <button
                    type="button"
                    onClick={() => setDate(currentDoctor.next_available_date)}
                    className="ml-2 font-bold underline"
                  >
                    Jump to {currentDoctor.next_available_date}
                  </button>
                )}
              </div>
            ) : (
              <div className="grid grid-cols-3 gap-2.5 sm:grid-cols-4 md:grid-cols-5">
                {slots.map((s) => (
                  <button
                    type="button"
                    key={s.time}
                    onClick={() => setSelectedSlot(s.time)}
                    className={`rounded-xl border px-3 py-2.5 text-xs font-bold transition ${
                      selectedSlot === s.time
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

          <div>
            <label className="label-text">4. Reason for Visit / Notes</label>
            <input
              className="input-field"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              maxLength={250}
              placeholder="General Consultation"
            />
          </div>

          {currentDoctor && selectedSlot && (
            <div className="rounded-xl border border-sky-200 bg-sky-50/70 px-4 py-3 text-sm text-[#0B3B66]">
              <strong>Summary:</strong> {currentDoctor.full_name} ({currentDoctor.specialization}) on{' '}
              <strong>{date}</strong> at{' '}
              <strong>{slots.find((s) => s.time === selectedSlot)?.label || selectedSlot}</strong> •
              Fee: <strong>${Number(currentDoctor.consultation_fee).toFixed(2)}</strong>
            </div>
          )}

          <button type="submit" disabled={submitting || !selectedSlot} className="btn-primary w-full py-3">
            <CalendarCheck2 className="h-4 w-4" />
            {submitting ? 'Confirming Booking...' : '5. Confirm Booking'}
          </button>
        </form>

        <div>
          {currentDoctor && <DoctorCard doctor={currentDoctor} />}
        </div>
      </div>
    </Layout>
  );
}
