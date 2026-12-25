import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  CalendarCheck2,
  CalendarDays,
  CheckCircle2,
  Clock,
  ShieldCheck,
  Stethoscope,
  Users,
} from 'lucide-react';
import api from '../api/client';
import { useAuth } from '../context/AuthContext';
import Navbar from '../components/Navbar';
import MetricCard from '../components/MetricCard';
import DoctorCard from '../components/DoctorCard';

const SERVICES = [
  { title: 'Cardiology', desc: 'Preventive heart screenings, ECG evaluations, and cardiac consultations.' },
  { title: 'Neurology', desc: 'Migraine management, vertigo follow-ups, and neuro-rehabilitation care.' },
  { title: 'Pediatrics', desc: 'Child wellness exams, immunizations, and growth tracking visits.' },
  { title: 'Orthopedics', desc: 'Sports injury recovery, joint preservation, and mobility reviews.' },
  { title: 'Dermatology', desc: 'Diagnosis and treatment for eczema, skin allergies, and dermatitis.' },
  { title: 'Smart Scheduling', desc: 'Live slot checks, instant booking codes, and zero double bookings.' },
];

const BENEFITS = [
  { icon: ShieldCheck, title: 'Zero Double Bookings', desc: 'Database-level unique constraints and atomic transactions stop conflicts.' },
  { icon: Clock, title: 'Instant Availability', desc: 'Cancelled appointments release slots immediately unless blocked by staff.' },
  { icon: Users, title: 'Role-Based Security', desc: 'JWT auth with protected dashboards for Patients, Doctors, and Admins.' },
  { icon: BarChart3, title: 'Live Analytics & Audit', desc: 'Interactive Recharts trends, CSV exports, and full change logs.' },
];

export default function HomePage() {
  const { isAuthenticated, user, dashboardPath } = useAuth();
  const navigate = useNavigate();
  const [stats, setStats] = useState({
    total_doctors: 0,
    total_patients: 0,
    total_appointments: 0,
    today_appointments: 0,
  });
  const [doctors, setDoctors] = useState([]);

  useEffect(() => {
    api.get('/api/public/stats').then((r) => setStats(r.data)).catch(() => {});
    api.get('/api/doctors').then((r) => setDoctors((r.data.doctors || []).slice(0, 3))).catch(() => {});
  }, []);

  const handleBookDoctor = (doc) => {
    navigate(`/book?doctor=${doc.doctor_id}`);
  };

  return (
    <div className="min-h-screen bg-[#F4F8FB]">
      <Navbar />

      <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        {/* Hero Banner */}
        <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-[#0B4F8A] via-[#0E6BA8] to-[#0D9488] px-6 py-14 text-white shadow-xl sm:px-12 sm:py-16">
          <div className="absolute -right-16 -top-16 h-64 w-64 rounded-full bg-white/10 blur-2xl" />
          <div className="relative max-w-3xl">
            <img
              src="/mouritech-logo.png"
              alt="Mouritech"
              className="mb-5 h-16 w-auto max-w-[220px] rounded-xl bg-white px-3 py-1 object-contain shadow-sm"
            />
            <span className="inline-flex items-center gap-2 rounded-full border border-white/25 bg-white/15 px-3.5 py-1 text-xs font-bold uppercase tracking-wider">
              <Activity className="h-3.5 w-3.5" /> Centralized Healthcare Scheduling
            </span>
            <h1 className="mt-5 text-3xl font-extrabold leading-tight sm:text-5xl">
              CarePulse Medical Center
              <span className="block text-teal-200">Appointment Management</span>
            </h1>
            <p className="mt-4 max-w-2xl text-base leading-relaxed text-sky-100 sm:text-lg">
              Book specialist appointments online in seconds, prevent scheduling conflicts
              automatically, manage doctor availability, and monitor live hospital operations
              from one modern React + FastAPI platform.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                to="/book"
                className="inline-flex items-center gap-2 rounded-xl bg-white px-5 py-3 text-sm font-bold text-[#0B4F8A] shadow-md transition hover:bg-sky-50"
              >
                <CalendarCheck2 className="h-4 w-4" /> Book Appointment
              </Link>
              <Link
                to="/doctors"
                className="inline-flex items-center gap-2 rounded-xl border border-white/40 bg-white/10 px-5 py-3 text-sm font-bold text-white transition hover:bg-white/20"
              >
                <Stethoscope className="h-4 w-4" /> Find Doctors
              </Link>
              {isAuthenticated ? (
                <Link
                  to={dashboardPath(user.role)}
                  className="inline-flex items-center gap-2 rounded-xl border border-teal-300/60 bg-teal-500/30 px-5 py-3 text-sm font-bold text-white transition hover:bg-teal-500/45"
                >
                  Open Dashboard
                </Link>
              ) : (
                <>
                  <Link
                    to="/login"
                    className="inline-flex items-center gap-2 rounded-xl border border-white/30 bg-transparent px-5 py-3 text-sm font-bold text-white transition hover:bg-white/15"
                  >
                    Login
                  </Link>
                  <Link
                    to="/register"
                    className="inline-flex items-center gap-2 rounded-xl border border-teal-300/60 bg-teal-500/30 px-5 py-3 text-sm font-bold text-white transition hover:bg-teal-500/45"
                  >
                    Register
                  </Link>
                </>
              )}
            </div>
          </div>
        </section>

        {/* Live Metrics */}
        <section className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <MetricCard label="Specialist Doctors" value={stats.total_doctors} note="Active departments" accent="blue" icon={Stethoscope} />
          <MetricCard label="Registered Patients" value={stats.total_patients} note="Trusted care network" accent="teal" icon={Users} />
          <MetricCard label="Total Appointments" value={stats.total_appointments} note="Conflict-free bookings" accent="green" icon={CalendarDays} />
          <MetricCard label="Today's Visits" value={stats.today_appointments} note="Live clinic queue" accent="amber" icon={CheckCircle2} />
        </section>

        {/* Services */}
        <section className="mt-12">
          <h2 className="text-2xl font-extrabold text-[#0B3B66]">Specialized Hospital Services</h2>
          <p className="mt-1 text-sm text-slate-500">Comprehensive care departments powered by real-time scheduling.</p>
          <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {SERVICES.map((svc) => (
              <div key={svc.title} className="card p-5 transition hover:border-teal-200 hover:shadow-md">
                <h3 className="text-base font-bold text-[#0B3B66]">{svc.title}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-slate-600">{svc.desc}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Benefits */}
        <section className="mt-12">
          <h2 className="text-2xl font-extrabold text-[#0B3B66]">Why CarePulse</h2>
          <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {BENEFITS.map(({ icon: Icon, title, desc }) => (
              <div key={title} className="card border-t-4 border-t-[#0D9488] p-5">
                <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="text-base font-bold text-[#0B3B66]">{title}</h3>
                <p className="mt-1 text-sm text-slate-600">{desc}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Featured Doctors */}
        {doctors.length > 0 && (
          <section className="mt-12 pb-8">
            <div className="flex items-end justify-between gap-4">
              <div>
                <h2 className="text-2xl font-extrabold text-[#0B3B66]">Meet Our Specialists</h2>
                <p className="mt-1 text-sm text-slate-500">Experienced doctors ready for online appointment booking.</p>
              </div>
              <Link to="/doctors" className="text-sm font-bold text-[#0B5FA5] hover:underline">
                View all →
              </Link>
            </div>
            <div className="mt-5 grid gap-5 md:grid-cols-3">
              {doctors.map((doc) => (
                <DoctorCard key={doc.doctor_id} doctor={doc} onBook={handleBookDoctor} />
              ))}
            </div>
          </section>
        )}
      </main>

      <footer className="border-t border-slate-200 bg-white py-6 text-center text-xs text-slate-500">
        CarePulse Medical Center • Hospital Appointment Management System (React + FastAPI + SQLite)
      </footer>
    </div>
  );
}
