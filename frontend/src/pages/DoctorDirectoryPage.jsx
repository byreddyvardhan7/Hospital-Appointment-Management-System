import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, Stethoscope, X } from 'lucide-react';
import api from '../api/client';
import { useAuth } from '../context/AuthContext';
import Navbar from '../components/Navbar';
import Layout from '../components/Layout';
import DoctorCard from '../components/DoctorCard';
import { EmptyState, PageHeader } from '../components/Feedback';

function DirectoryContent() {
  const navigate = useNavigate();
  const [doctors, setDoctors] = useState([]);
  const [specs, setSpecs] = useState(['All']);
  const [query, setQuery] = useState('');
  const [selectedSpec, setSelectedSpec] = useState('All');
  const [loading, setLoading] = useState(true);
  const [profileDoc, setProfileDoc] = useState(null);

  useEffect(() => {
    api.get('/api/doctors/specializations').then((r) => {
      setSpecs(['All', ...(r.data.specializations || [])]);
    });
  }, []);

  useEffect(() => {
    let active = true;
    setLoading(true);
    const timer = setTimeout(() => {
      api
        .get('/api/doctors', { params: { query, specialization: selectedSpec } })
        .then((r) => {
          if (active) setDoctors(r.data.doctors || []);
        })
        .finally(() => {
          if (active) setLoading(false);
        });
    }, 180);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [query, selectedSpec]);

  return (
    <>
      <PageHeader
        title="Doctor Directory"
        subtitle="Search specialists by name, qualification, or department and view open slots."
      />

      <div className="card mb-6 grid gap-3 p-4 sm:grid-cols-3">
        <div className="relative sm:col-span-2">
          <Search className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
          <input
            className="input-field pl-10"
            placeholder="Search doctor name, specialization, or qualification..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
        <select
          className="input-field"
          value={selectedSpec}
          onChange={(e) => setSelectedSpec(e.target.value)}
        >
          {specs.map((s) => (
            <option key={s} value={s}>
              {s === 'All' ? 'All Specializations' : s}
            </option>
          ))}
        </select>
      </div>

      {loading ? (
        <div className="card p-10 text-center text-sm text-slate-500">Searching doctors...</div>
      ) : doctors.length === 0 ? (
        <EmptyState
          icon={Stethoscope}
          title="No doctors found"
          description="Try adjusting your search query or selecting a different specialization."
        />
      ) : (
        <div className="grid gap-5 md:grid-cols-2">
          {doctors.map((doc) => (
            <DoctorCard
              key={doc.doctor_id}
              doctor={doc}
              showSlots
              onBook={(d) => navigate(`/book?doctor=${d.doctor_id}`)}
              onViewProfile={setProfileDoc}
            />
          ))}
        </div>
      )}

      {profileDoc && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-sm">
          <div className="card w-full max-w-md p-6 shadow-xl">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h3 className="text-xl font-bold text-[#0B3B66]">{profileDoc.full_name}</h3>
                <p className="text-xs text-slate-500">{profileDoc.qualification}</p>
              </div>
              <button onClick={() => setProfileDoc(null)} className="rounded-lg p-1 text-slate-400 hover:bg-slate-100">
                <X className="h-5 w-5" />
              </button>
            </div>
            <span className="mt-3 inline-block rounded-full border border-teal-200 bg-teal-50 px-2.5 py-0.5 text-xs font-semibold text-teal-700">
              {profileDoc.specialization}
            </span>
            <p className="mt-3 text-sm leading-relaxed text-slate-600">{profileDoc.bio}</p>
            <div className="mt-4 space-y-1.5 border-t border-slate-100 pt-3 text-sm text-slate-700">
              <p><strong>Experience:</strong> {profileDoc.experience} years</p>
              <p><strong>Consultation Fee:</strong> ${Number(profileDoc.consultation_fee).toFixed(2)}</p>
              <p><strong>Email:</strong> {profileDoc.email}</p>
              <p><strong>Phone:</strong> {profileDoc.phone}</p>
            </div>
            <div className="mt-5 flex justify-end gap-2">
              <button onClick={() => setProfileDoc(null)} className="btn-secondary">
                Close
              </button>
              <button
                onClick={() => {
                  const id = profileDoc.doctor_id;
                  setProfileDoc(null);
                  navigate(`/book?doctor=${id}`);
                }}
                className="btn-primary"
              >
                Book Appointment
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}

export default function DoctorDirectoryPage() {
  const { isAuthenticated } = useAuth();
  if (isAuthenticated) {
    return (
      <Layout>
        <DirectoryContent />
      </Layout>
    );
  }
  return (
    <div className="min-h-screen bg-[#F4F8FB]">
      <Navbar />
      <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <DirectoryContent />
      </main>
    </div>
  );
}
