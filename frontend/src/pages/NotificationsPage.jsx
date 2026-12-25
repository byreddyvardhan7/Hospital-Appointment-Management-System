import { useEffect, useState } from 'react';
import { Bell, CheckCheck } from 'lucide-react';
import api, { getErrorMessage } from '../api/client';
import Layout from '../components/Layout';
import { EmptyState, PageHeader, Toast } from '../components/Feedback';

export default function NotificationsPage() {
  const [data, setData] = useState({ delivery_mode: 'Demo In-App Mode', unread_count: 0, notifications: [] });
  const [feedback, setFeedback] = useState({ message: '', type: 'success' });

  const load = async () => {
    try {
      const res = await api.get('/api/notifications');
      setData(res.data);
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    }
  };

  useEffect(() => {
    load();
  }, []);

  const markAllRead = async () => {
    try {
      await api.post('/api/notifications/read-all');
      setFeedback({ message: 'All notifications marked as read.', type: 'success' });
      load();
    } catch (err) {
      setFeedback({ message: getErrorMessage(err), type: 'error' });
    }
  };

  return (
    <Layout>
      <PageHeader
        title="Notifications Center"
        subtitle={`Delivery mode: ${data.delivery_mode} • ${data.unread_count} unread`}
        action={
          data.unread_count > 0 && (
            <button onClick={markAllRead} className="btn-secondary">
              <CheckCheck className="h-4 w-4" /> Mark all read
            </button>
          )
        }
      />

      <Toast
        message={feedback.message}
        type={feedback.type}
        onClose={() => setFeedback({ message: '', type: 'success' })}
      />

      {data.notifications.length === 0 ? (
        <EmptyState
          icon={Bell}
          title="No notifications yet"
          description="Booking confirmations, cancellations, rescheduling updates, and reminders will appear here."
        />
      ) : (
        <div className="space-y-3">
          {data.notifications.map((n) => (
            <div
              key={n.notification_id}
              className={`card border-l-4 p-4 ${
                n.is_read ? 'border-l-[#0B5FA5]' : 'border-l-[#0D9488] bg-teal-50/40'
              }`}
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <h3 className="text-sm font-bold text-[#0B3B66]">{n.subject}</h3>
                <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-600">
                  {n.notification_status}
                </span>
              </div>
              <p className="mt-1.5 text-sm text-slate-700">{n.message}</p>
              <p className="mt-2 text-[11px] text-slate-500">
                {n.notification_type.replace(/_/g, ' ')} • {n.created_at.replace('T', ' ').slice(0, 16)} UTC
              </p>
            </div>
          ))}
        </div>
      )}
    </Layout>
  );
}
