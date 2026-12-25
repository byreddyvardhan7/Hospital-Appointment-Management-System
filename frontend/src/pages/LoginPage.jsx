import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LogIn } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { getErrorMessage } from '../api/client';
import Navbar from '../components/Navbar';
import { Toast } from '../components/Feedback';

const DEMO_ACCOUNTS = [
  { label: 'Demo Patient', email: 'aarav.patel@example.demo', password: 'Patient@123' },
  { label: 'Demo Doctor', email: 'ananya.sharma@carepulse.demo', password: 'Doctor@123' },
  { label: 'Demo Admin', email: 'admin@carepulse.demo', password: 'Admin@123' },
];

export default function LoginPage() {
  const { login, dashboardPath } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const performLogin = async (targetEmail, targetPassword) => {
    setError('');
    setSubmitting(true);
    try {
      const user = await login(targetEmail, targetPassword);
      const from = location.state?.from;
      if (from && user.role === 'patient') {
        navigate(from, { replace: true });
      } else {
        navigate(dashboardPath(user.role), { replace: true });
      }
    } catch (err) {
      setError(getErrorMessage(err, 'Invalid email or password.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    performLogin(email, password);
  };

  return (
    <div className="min-h-screen bg-[#F4F8FB]">
      <Navbar />
      <div className="mx-auto flex max-w-md flex-col px-4 py-12">
        <div className="card p-7 shadow-md">
          <div className="mb-6 text-center">
            <img
              src="/mouritech-logo.png"
              alt="Mouritech"
              className="mx-auto mb-4 h-14 w-auto max-w-[180px] object-contain"
            />
            <h1 className="text-2xl font-extrabold text-[#0B3B66]">Secure Login</h1>
            <p className="mt-1 text-sm text-slate-500">
              Sign in as Patient, Doctor, or Administrator
            </p>
          </div>

          <Toast message={error} type="error" onClose={() => setError('')} />

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="label-text">Email Address</label>
              <input
                type="email"
                className="input-field"
                placeholder="you@carepulse.demo"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>

            <div>
              <label className="label-text">Password</label>
              <input
                type="password"
                className="input-field"
                placeholder="Enter your password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>

            <button type="submit" disabled={submitting} className="btn-primary w-full py-3">
              <LogIn className="h-4 w-4" />
              {submitting ? 'Signing in...' : 'Sign In'}
            </button>
          </form>

          <div className="mt-6 rounded-xl border border-dashed border-sky-300 bg-sky-50/70 p-4 text-xs text-sky-900">
            <p className="font-bold">Hackathon Demo Accounts (Synthetic Data)</p>
            <ul className="mt-1.5 space-y-1 text-[11px]">
              <li><strong>Admin:</strong> admin@carepulse.demo / Admin@123</li>
              <li><strong>Doctor:</strong> ananya.sharma@carepulse.demo / Doctor@123</li>
              <li><strong>Patient:</strong> aarav.patel@example.demo / Patient@123</li>
            </ul>
            <div className="mt-3 grid grid-cols-3 gap-2">
              {DEMO_ACCOUNTS.map((acct) => (
                <button
                  key={acct.label}
                  type="button"
                  disabled={submitting}
                  onClick={() => performLogin(acct.email, acct.password)}
                  className="rounded-lg border border-sky-200 bg-white px-2 py-1.5 text-[11px] font-bold text-[#0B4F8A] transition hover:bg-sky-100"
                >
                  {acct.label}
                </button>
              ))}
            </div>
          </div>

          <p className="mt-6 text-center text-sm text-slate-600">
            New patient?{' '}
            <Link to="/register" className="font-bold text-[#0D9488] hover:underline">
              Create an account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
