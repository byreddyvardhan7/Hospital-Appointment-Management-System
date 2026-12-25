import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { getErrorMessage } from '../api/client';
import Navbar from '../components/Navbar';
import { Toast } from '../components/Feedback';

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    phone: '',
    password: '',
    confirm_password: '',
  });
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const setField = (k) => (e) => setForm((prev) => ({ ...prev, [k]: e.target.value }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (form.password !== form.confirm_password) {
      setError('Passwords do not match.');
      return;
    }
    setSubmitting(true);
    try {
      await register(form);
      navigate('/patient', { replace: true });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F4F8FB]">
      <Navbar />
      <div className="mx-auto flex max-w-lg flex-col px-4 py-12">
        <div className="card p-7 shadow-md">
          <div className="mb-6 text-center">
            <img
              src="/mouritech-logo.png"
              alt="Mouritech"
              className="mx-auto mb-4 h-14 w-auto max-w-[180px] object-contain"
            />
            <h1 className="text-2xl font-extrabold text-[#0B3B66]">Patient Registration</h1>
            <p className="mt-1 text-sm text-slate-500">
              Create your secure account to book and manage doctor appointments
            </p>
          </div>

          <Toast message={error} type="error" onClose={() => setError('')} />

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="label-text">Full Name *</label>
              <input
                className="input-field"
                placeholder="Jordan Taylor"
                value={form.full_name}
                onChange={setField('full_name')}
                required
              />
            </div>

            <div>
              <label className="label-text">Email Address *</label>
              <input
                type="email"
                className="input-field"
                placeholder="jordan.taylor@example.com"
                value={form.email}
                onChange={setField('email')}
                required
              />
            </div>

            <div>
              <label className="label-text">Phone Number *</label>
              <input
                className="input-field"
                placeholder="+1-555-0199"
                value={form.phone}
                onChange={setField('phone')}
                required
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="label-text">Password *</label>
                <input
                  type="password"
                  className="input-field"
                  placeholder="Min 8 chars, letter+number"
                  value={form.password}
                  onChange={setField('password')}
                  required
                  minLength={8}
                />
              </div>
              <div>
                <label className="label-text">Confirm Password *</label>
                <input
                  type="password"
                  className="input-field"
                  placeholder="Re-enter password"
                  value={form.confirm_password}
                  onChange={setField('confirm_password')}
                  required
                  minLength={8}
                />
              </div>
            </div>

            <button type="submit" disabled={submitting} className="btn-primary w-full py-3">
              <UserPlus className="h-4 w-4" />
              {submitting ? 'Creating Account...' : 'Create Patient Account'}
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-slate-600">
            Already registered?{' '}
            <Link to="/login" className="font-bold text-[#0B5FA5] hover:underline">
              Sign in here
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
