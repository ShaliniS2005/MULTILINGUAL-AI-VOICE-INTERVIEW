import { useEffect, useState } from 'react';
import { Users, FileText, Mic, CheckCircle2, ShieldAlert } from 'lucide-react';
import { Doughnut } from 'react-chartjs-2';
import { Chart as ChartJS, ArcElement, Tooltip, Legend } from 'chart.js';
import SidebarLayout from '../components/SidebarLayout';
import api from '../api/client';

ChartJS.register(ArcElement, Tooltip, Legend);

export default function AdminDashboardPage() {
  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [interviews, setInterviews] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadAll = async () => {
    try {
      const [sRes, uRes, iRes] = await Promise.all([
        api.get('/api/admin/stats'),
        api.get('/api/admin/users'),
        api.get('/api/admin/interviews'),
      ]);
      setStats(sRes.data);
      setUsers(uRes.data.users || []);
      setInterviews(iRes.data.interviews || []);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load admin metrics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const toggleUserActive = async (user) => {
    try {
      await api.patch(`/api/admin/users/${user.id}`, { is_active: !user.is_active });
      await loadAll();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to update user status.');
    }
  };

  const toggleUserRole = async (user) => {
    const nextRole = user.role === 'admin' ? 'candidate' : 'admin';
    try {
      await api.patch(`/api/admin/users/${user.id}`, { role: nextRole });
      await loadAll();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to update user role.');
    }
  };

  const langBreakdown = stats?.language_breakdown || [];
  const doughnutData = {
    labels: langBreakdown.map((l) => l.language),
    datasets: [
      {
        data: langBreakdown.map((l) => l.count),
        backgroundColor: ['#4f46e5', '#06b6d4', '#f59e0b', '#10b981'],
      },
    ],
  };

  return (
    <SidebarLayout
      title="Admin Platform Dashboard"
      subtitle="Monitor platform users, resumes, multilingual interview metrics, and completions"
    >
      {loading ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center text-sm text-slate-500">
          Loading admin analytics...
        </div>
      ) : error ? (
        <div className="bg-rose-50 border border-rose-200 rounded-2xl p-6 text-rose-700 text-sm flex items-center gap-2">
          <ShieldAlert className="w-5 h-5" />
          <span>{error}</span>
        </div>
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
              <div className="flex items-center justify-between text-slate-500 text-sm">
                <span>Registered Users</span>
                <Users className="w-5 h-5 text-brand-600" />
              </div>
              <p className="mt-2 text-3xl font-bold text-slate-900">{stats.total_users}</p>
            </div>
            <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
              <div className="flex items-center justify-between text-slate-500 text-sm">
                <span>Uploaded Resumes</span>
                <FileText className="w-5 h-5 text-indigo-600" />
              </div>
              <p className="mt-2 text-3xl font-bold text-slate-900">{stats.total_resumes}</p>
            </div>
            <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
              <div className="flex items-center justify-between text-slate-500 text-sm">
                <span>Total Interviews</span>
                <Mic className="w-5 h-5 text-amber-600" />
              </div>
              <p className="mt-2 text-3xl font-bold text-slate-900">{stats.total_interviews}</p>
              <p className="text-xs text-slate-500 mt-1">{stats.completed_interviews} completed</p>
            </div>
            <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
              <div className="flex items-center justify-between text-slate-500 text-sm">
                <span>Completion & Avg Score</span>
                <CheckCircle2 className="w-5 h-5 text-emerald-600" />
              </div>
              <p className="mt-2 text-3xl font-bold text-slate-900">{stats.completion_rate}%</p>
              <p className="text-xs text-slate-500 mt-1">Platform avg: {stats.average_platform_score}%</p>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
              <h3 className="font-bold text-slate-900 mb-4">Interviews by Language</h3>
              {langBreakdown.length > 0 ? (
                <div className="h-56 flex items-center justify-center">
                  <Doughnut data={doughnutData} options={{ maintainAspectRatio: false }} />
                </div>
              ) : (
                <p className="text-sm text-slate-400 text-center py-10">No interviews yet.</p>
              )}
            </div>

            <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
              <div className="px-6 py-4 border-b border-slate-100">
                <h3 className="font-bold text-slate-900">User Management</h3>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="px-5 py-3">Name</th>
                      <th className="px-5 py-3">Email</th>
                      <th className="px-5 py-3">Role</th>
                      <th className="px-5 py-3">Activity</th>
                      <th className="px-5 py-3 text-right">Controls</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {users.map((u) => (
                      <tr key={u.id}>
                        <td className="px-5 py-3 font-medium text-slate-900">{u.name}</td>
                        <td className="px-5 py-3 text-slate-600">{u.email}</td>
                        <td className="px-5 py-3 capitalize">{u.role}</td>
                        <td className="px-5 py-3 text-xs text-slate-500">
                          {u.resume_count} resumes · {u.interview_count} interviews
                        </td>
                        <td className="px-5 py-3 text-right space-x-2">
                          <button
                            type="button"
                            onClick={() => toggleUserRole(u)}
                            className="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-xs font-semibold"
                          >
                            Make {u.role === 'admin' ? 'Candidate' : 'Admin'}
                          </button>
                          <button
                            type="button"
                            onClick={() => toggleUserActive(u)}
                            className={`px-2.5 py-1 rounded-lg text-xs font-semibold ${
                              u.is_active
                                ? 'bg-rose-50 text-rose-700 hover:bg-rose-100'
                                : 'bg-emerald-50 text-emerald-700 hover:bg-emerald-100'
                            }`}
                          >
                            {u.is_active ? 'Disable' : 'Enable'}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-100">
              <h3 className="font-bold text-slate-900">Recent Platform Interviews</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="px-5 py-3">Candidate</th>
                    <th className="px-5 py-3">Job Role</th>
                    <th className="px-5 py-3">Language</th>
                    <th className="px-5 py-3">Status</th>
                    <th className="px-5 py-3">Score</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {interviews.map((item) => (
                    <tr key={item.id}>
                      <td className="px-5 py-3">
                        <p className="font-medium text-slate-900">{item.candidate_name}</p>
                        <p className="text-xs text-slate-500">{item.candidate_email}</p>
                      </td>
                      <td className="px-5 py-3">{item.job_role}</td>
                      <td className="px-5 py-3">{item.language}</td>
                      <td className="px-5 py-3 capitalize">{item.status}</td>
                      <td className="px-5 py-3 font-semibold">
                        {item.percentage !== null && item.percentage !== undefined ? `${item.percentage}%` : '—'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </SidebarLayout>
  );
}
