import { useState } from 'react';
import { Save } from 'lucide-react';
import api, { getErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import Layout from '../components/Layout';
import { PageHeader, Toast } from '../components/Feedback';

export default function ProfilePage() {
  const { user, updateLocalUser } = useAuth();
  const [form, setForm] = useState({
    full_name: user?.full_name || '',
    phone: user?.phone || '',
    current_password: '',
    new_password: '',
  });
  const [feedback, setFeedback] = useState({ message: '', type: 'success' });
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setFeedback({ message: '', type: 'success' });
    try {
      const { data } = await api.put('/api/patient/profile', form);
      updateLocalUser(data);
      setForm((prev) => ({ ...prev, current_password: '', new_password: '' }));
      setFeedback({ message: 'Profile updated successfully.', type: 'success' });
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    } finally {
      setSaving(false);
    }
  };

  return (
    <Layout>
      <PageHeader
        title="My Profile"
        subtitle="Update your contact information or change your account password."
      />

      <Toast
        message={feedback.message}
        type={feedback.type}
        onClose={() => setFeedback({ message: '', type: 'success' })}
      />

      <form onSubmit={handleSubmit} className="card max-w-xl space-y-4 p-6">
        <div>
          <label className="label-text">Full Name</label>
          <input
            className="input-field"
            value={form.full_name}
            onChange={(e) => setForm({ ...form, full_name: e.target.value })}
            required
          />
        </div>

        <div>
          <label className="label-text">Email Address (Read-only)</label>
          <input className="input-field bg-slate-50 text-slate-500" value={user?.email || ''} disabled />
        </div>

        <div>
          <label className="label-text">Phone Number</label>
          <input
            className="input-field"
            value={form.phone}
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
            required
          />
        </div>

        <div className="border-t border-slate-100 pt-4">
          <p className="mb-3 text-xs font-semibold text-slate-500">Optional: Change Password</p>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="label-text">Current Password</label>
              <input
                type="password"
                className="input-field"
                value={form.current_password}
                onChange={(e) => setForm({ ...form, current_password: e.target.value })}
              />
            </div>
            <div>
              <label className="label-text">New Password</label>
              <input
                type="password"
                className="input-field"
                value={form.new_password}
                onChange={(e) => setForm({ ...form, new_password: e.target.value })}
              />
            </div>
          </div>
        </div>

        <button type="submit" disabled={saving} className="btn-primary">
          <Save className="h-4 w-4" />
          {saving ? 'Saving...' : 'Save Changes'}
        </button>
      </form>
    </Layout>
  );
}
