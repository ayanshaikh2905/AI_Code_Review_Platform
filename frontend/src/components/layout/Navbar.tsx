import React from 'react';
import { useAuthStore } from '../../store/useAuthStore';
import { LogOut, User, Github, Bell } from 'lucide-react';

export const Navbar: React.FC = () => {
  const { user, logout } = useAuthStore();

  return (
    <header className="h-16 bg-slate-900/60 backdrop-blur-md border-b border-slate-800/80 px-6 flex items-center justify-between sticky top-0 z-40">
      <div className="flex items-center space-x-4">
        <h2 className="text-sm font-semibold text-slate-300">Dashboard</h2>
      </div>

      <div className="flex items-center space-x-4">
        <button className="p-2 rounded-xl bg-slate-800/60 text-slate-400 hover:text-slate-200 border border-slate-700/50 transition">
          <Bell className="h-4 w-4" />
        </button>

        {user ? (
          <div className="flex items-center space-x-3 bg-slate-800/40 border border-slate-700/40 py-1.5 px-3 rounded-full">
            <img
              src={user.avatar_url || `https://ui-avatars.com/api/?name=${encodeURIComponent(user.email)}&background=6366f1&color=fff`}
              alt="Avatar"
              className="h-7 w-7 rounded-full object-cover border border-indigo-500/50"
            />
            <span className="text-xs font-medium text-slate-200">{user.full_name || user.email}</span>
            <button
              onClick={logout}
              title="Logout"
              className="text-slate-400 hover:text-rose-400 p-1 transition"
            >
              <LogOut className="h-3.5 w-3.5" />
            </button>
          </div>
        ) : (
          <a
            href="/login"
            className="flex items-center space-x-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold px-4 py-2 rounded-xl transition shadow-lg shadow-indigo-600/20"
          >
            <Github className="h-3.5 w-3.5" />
            <span>Sign In</span>
          </a>
        )}
      </div>
    </header>
  );
};
