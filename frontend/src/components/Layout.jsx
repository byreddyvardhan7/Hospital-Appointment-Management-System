import { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  Bell,
  CalendarDays,
  CalendarPlus,
  Clock,
  Home,
  LayoutDashboard,
  LogOut,
  Menu,
  Stethoscope,
  UserCircle,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

function getNavItems(role) {
  const common = [{ to: '/', label: 'Home', icon: Home }];
  if (role === 'patient') {
    return [
      ...common,
      { to: '/patient', label: 'Patient Dashboard', icon: LayoutDashboard },
      { to: '/doctors', label: 'Doctor Directory', icon: Stethoscope },
      { to: '/book', label: 'Book Appointment', icon: CalendarPlus },
      { to: '/appointments', label: 'My Appointments', icon: CalendarDays },
      { to: '/notifications', label: 'Notifications', icon: Bell },
      { to: '/profile', label: 'My Profile', icon: UserCircle },
    ];
  }
  if (role === 'doctor') {
    return [
      ...common,
      { to: '/doctor', label: 'Doctor Dashboard', icon: LayoutDashboard },
      { to: '/availability', label: 'Availability', icon: Clock },
      { to: '/doctors', label: 'Doctor Directory', icon: Stethoscope },
      { to: '/notifications', label: 'Notifications', icon: Bell },
      { to: '/profile', label: 'My Profile', icon: UserCircle },
    ];
  }
  return [
    ...common,
    { to: '/admin', label: 'Admin Dashboard', icon: LayoutDashboard },
    { to: '/reports', label: 'Reports & Analytics', icon: BarChart3 },
    { to: '/book', label: 'Book Appointment', icon: CalendarPlus },
    { to: '/availability', label: 'Availability', icon: Clock },
    { to: '/doctors', label: 'Doctor Directory', icon: Stethoscope },
    { to: '/notifications', label: 'Notifications', icon: Bell },
    { to: '/profile', label: 'My Profile', icon: UserCircle },
  ];
}

export default function Layout({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const items = getNavItems(user?.role);

  const SidebarContent = () => (
    <div className="flex h-full flex-col bg-gradient-to-b from-[#0B3B66] via-[#0E4F7A] to-[#0D6E7A] text-white">
      <div className="flex items-center justify-between border-b border-white/15 px-5 py-5">
        <div className="flex items-center">
          <div className="flex h-12 w-[168px] items-center justify-center overflow-hidden rounded-lg bg-white px-2">
            <img
              src="/mouritech-logo.png"
              alt="Mouritech"
              className="h-10 w-full object-contain"
            />
          </div>
        </div>
        <button onClick={() => setSidebarOpen(false)} className="lg:hidden">
          <X className="h-5 w-5 text-white/80" />
        </button>
      </div>

      {user && (
        <div className="mx-4 mt-4 rounded-xl border border-white/15 bg-white/10 px-3.5 py-3">
          <p className="truncate text-sm font-bold">{user.full_name}</p>
          <p className="mt-0.5 text-[11px] font-semibold uppercase tracking-wider text-teal-200">
            {user.role}
          </p>
        </div>
      )}

      <nav className="mt-5 flex-1 space-y-1 overflow-y-auto px-3">
        {items.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-semibold transition ${
                isActive
                  ? 'bg-[#0D9488] text-white shadow-sm'
                  : 'text-sky-100 hover:bg-white/10 hover:text-white'
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-white/15 p-3">
        <button
          onClick={() => {
            logout();
            navigate('/');
          }}
          className="flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-semibold text-sky-100 transition hover:bg-white/10 hover:text-white"
        >
          <LogOut className="h-4 w-4" />
          Logout
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[#F4F8FB]">
      {/* Desktop Sidebar */}
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 lg:block">
        <SidebarContent />
      </aside>

      {/* Mobile Drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-64 shrink-0 shadow-2xl">
            <SidebarContent />
          </div>
          <div
            className="flex-1 bg-slate-900/50 backdrop-blur-sm"
            onClick={() => setSidebarOpen(false)}
          />
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-slate-200 bg-white px-4 lg:hidden">
          <button
            onClick={() => setSidebarOpen(true)}
            className="rounded-lg p-1.5 text-[#0B3B66] hover:bg-slate-100"
            aria-label="Open menu"
          >
            <Menu className="h-5 w-5" />
          </button>
          <img
            src="/mouritech-logo.png"
            alt="Mouritech"
            className="h-10 w-auto max-w-[150px] object-contain"
          />
          <span className="w-8" />
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6 lg:p-8">{children}</main>
      </div>
    </div>
  );
}
