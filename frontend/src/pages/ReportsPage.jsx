import { useEffect, useState } from 'react';
import { Download } from 'lucide-react';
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
import { PageHeader, Toast } from '../components/Feedback';

const STATUS_COLORS = {
  Booked: '#0B5FA5',
  'Checked In': '#0D9488',
  Completed: '#16A34A',
  Cancelled: '#DC2626',
  'No-show': '#D97706',
};

const REPORT_TABS = [
  { id: 'daily', label: 'Daily Appointments' },
  { id: 'doctor_wise', label: 'Doctor-Wise' },
  { id: 'status_dist', label: 'Status Distribution' },
  { id: 'monthly_trends', label: 'Monthly Trends' },
  { id: 'cancellation_stats', label: 'Cancellation Stats' },
];

export default function ReportsPage() {
  const [reports, setReports] = useState(null);
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [tab, setTab] = useState('daily');
  const [error, setError] = useState('');

  const loadReports = async (sDate, eDate) => {
    try {
      const params = {};
      if (sDate) params.start_date = sDate;
      if (eDate) params.end_date = eDate;
      const { data } = await api.get('/api/admin/reports', { params });
      setReports(data);
      if (!sDate && data.min_date) setStartDate(data.min_date);
      if (!eDate && data.max_date) setEndDate(data.max_date);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  useEffect(() => {
    loadReports('', '');
  }, []);

  const downloadCSV = async (reportType) => {
    try {
      const params = {};
      if (startDate) params.start_date = startDate;
      if (endDate) params.end_date = endDate;
      const res = await api.get(`/api/admin/reports/export/${reportType}`, {
        params,
        responseType: 'blob',
      });
      const url = URL.createObjectURL(new Blob([res.data], { type: 'text/csv' }));
      const a = document.createElement('a');
      a.href = url;
      a.download = reportType === 'full' ? 'hospital_appointments_full.csv' : `${reportType}_report.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(getErrorMessage(err, 'CSV export failed.'));
    }
  };

  const rows = reports ? reports[tab] || [] : [];
  const columns = rows.length > 0 ? Object.keys(rows[0]) : [];

  return (
    <Layout>
      <PageHeader
        title="Reports & Analytics"
        subtitle="Generate daily, doctor-wise, status distribution, monthly trend, and cancellation reports with CSV export."
        action={
          <button onClick={() => downloadCSV('full')} className="btn-primary">
            <Download className="h-4 w-4" /> Export Full CSV
          </button>
        }
      />

      <Toast message={error} type="error" onClose={() => setError('')} />

      <div className="card mb-6 flex flex-wrap items-end gap-4 p-4">
        <div>
          <label className="label-text">Start Date</label>
          <input type="date" className="input-field" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
        </div>
        <div>
          <label className="label-text">End Date</label>
          <input type="date" className="input-field" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
        </div>
        <button onClick={() => loadReports(startDate, endDate)} className="btn-secondary">
          Apply Filter
        </button>
        {reports && (
          <span className="ml-auto text-xs font-semibold text-slate-500">
            Showing {reports.total_rows} appointment(s)
          </span>
        )}
      </div>

      <div className="mb-5 flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {REPORT_TABS.map((t) => (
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

      {reports && (
        <div className="space-y-6">
          <div className="card p-5">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="text-base font-bold text-[#0B3B66]">
                {REPORT_TABS.find((t) => t.id === tab)?.label}
              </h3>
              <button onClick={() => downloadCSV(tab)} className="btn-secondary py-1.5 text-xs">
                <Download className="h-3.5 w-3.5" /> Download CSV
              </button>
            </div>
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                {tab === 'daily' ? (
                  <BarChart data={reports.daily}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="Date" tick={{ fontSize: 10 }} />
                    <YAxis allowDecimals={false} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="Total" fill="#0B5FA5" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="Completed" fill="#16A34A" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="Cancelled" fill="#DC2626" radius={[6, 6, 0, 0]} />
                  </BarChart>
                ) : tab === 'doctor_wise' ? (
                  <BarChart data={reports.doctor_wise}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="Doctor Name" tick={{ fontSize: 10 }} />
                    <YAxis allowDecimals={false} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="Completed" fill="#16A34A" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="Cancelled" fill="#DC2626" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="No_Show" fill="#D97706" radius={[6, 6, 0, 0]} />
                  </BarChart>
                ) : tab === 'status_dist' ? (
                  <PieChart>
                    <Pie data={reports.status_dist} dataKey="Count" nameKey="Status" innerRadius={60} outerRadius={110} label>
                      {reports.status_dist.map((entry) => (
                        <Cell key={entry.Status} fill={STATUS_COLORS[entry.Status] || '#0B5FA5'} />
                      ))}
                    </Pie>
                    <Tooltip />
                    <Legend />
                  </PieChart>
                ) : tab === 'monthly_trends' ? (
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
                ) : (
                  <BarChart data={reports.cancellation_stats}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="Doctor Name" tick={{ fontSize: 10 }} />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="Cancellation Rate (%)" fill="#DC2626" radius={[6, 6, 0, 0]} />
                  </BarChart>
                )}
              </ResponsiveContainer>
            </div>
          </div>

          <div className="card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                  <tr>
                    {columns.map((c) => (
                      <th key={c} className="px-4 py-3">
                        {c}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {rows.length === 0 ? (
                    <tr>
                      <td colSpan={Math.max(1, columns.length)} className="px-4 py-8 text-center text-slate-500">
                        No data in the selected range.
                      </td>
                    </tr>
                  ) : (
                    rows.map((r, i) => (
                      <tr key={i} className="hover:bg-slate-50/70">
                        {columns.map((c) => (
                          <td key={c} className="whitespace-nowrap px-4 py-3 text-slate-700">
                            {String(r[c])}
                          </td>
                        ))}
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </Layout>
  );
}
