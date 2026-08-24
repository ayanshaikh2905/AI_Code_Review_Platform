import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../services/api';
import { useAuthStore } from '../store/useAuthStore';
import { Cpu, Github, Mail, Lock, ArrowRight, UserPlus } from 'lucide-react';

export const LoginPage: React.FC = () => {
  const [isRegister, setIsRegister] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const navigate = useNavigate();
  const setAuth = useAuthStore((state) => state.setAuth);

  React.useEffect(() => {
    const urlParams = new URLSearchParams(window.location.search);
    const code = urlParams.get('code');
    if (code) {
      setLoading(true);
      api.post('/auth/github/callback', { code })
        .then((res) => {
          const { access_token, refresh_token } = res.data;
          return api.get('/users/me', { headers: { Authorization: `Bearer ${access_token}` } })
            .then((userRes) => {
              setAuth(userRes.data, access_token, refresh_token);
              navigate('/');
            });
        })
        .catch((err) => {
          setError(err.response?.data?.detail || 'GitHub OAuth authentication failed.');
        })
        .finally(() => setLoading(false));
    }
  }, [navigate, setAuth]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    setSuccessMsg('');

    if (isRegister) {
      // Create user account
      api.post('/auth/register', { email, password, full_name: fullName })
        .then(() => {
          setSuccessMsg('Account created successfully! Logging you in...');
          return api.post('/auth/login', { email, password });
        })
        .then((loginRes) => {
          const { access_token, refresh_token } = loginRes.data;
          return api.get('/users/me', { headers: { Authorization: `Bearer ${access_token}` } })
            .then((userRes) => {
              setAuth(userRes.data, access_token, refresh_token);
              navigate('/');
            });
        })
        .catch((err) => {
          setError(err.response?.data?.detail || 'Registration failed. User may already exist.');
        })
        .finally(() => setLoading(false));
    } else {
      // Login user
      api.post('/auth/login', { email, password })
        .then((res) => {
          const { access_token, refresh_token } = res.data;
          return api.get('/users/me', { headers: { Authorization: `Bearer ${access_token}` } })
            .then((userRes) => {
              setAuth(userRes.data, access_token, refresh_token);
              navigate('/');
            });
        })
        .catch((err) => {
          setError(err.response?.data?.detail || 'Invalid email or password. Click "Create Account" if you are new.');
        })
        .finally(() => setLoading(false));
    }
  };

  const handleGitHubOAuth = () => {
    window.location.href = `https://github.com/login/oauth/authorize?client_id=Ov23liW164EUCVxn3GNK&scope=user:email%20repo`;
  };

  return (
    <div className="min-h-screen bg-slate-950 flex items-center justify-center p-6 relative overflow-hidden">
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[500px] h-[500px] bg-indigo-600/10 rounded-full blur-3xl pointer-events-none"></div>

      <div className="glass-panel max-w-md w-full p-8 rounded-3xl space-y-6 border border-slate-800 shadow-2xl relative z-10">
        <div className="text-center space-y-2">
          <div className="h-12 w-12 rounded-2xl bg-indigo-600/20 border border-indigo-500/40 text-indigo-400 mx-auto flex items-center justify-center glow-indigo mb-3">
            <Cpu className="h-6 w-6" />
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-slate-100">Welcome to ReviewIQ</h2>
          <p className="text-xs text-slate-400">Enterprise AI Pull Request Review Platform</p>
        </div>

        {/* Tab Switcher */}
        <div className="flex items-center justify-center space-x-2 bg-slate-900 p-1 rounded-xl border border-slate-800">
          <button
            type="button"
            onClick={() => { setIsRegister(false); setError(''); }}
            className={`flex-1 py-2 text-xs font-semibold rounded-lg transition ${!isRegister ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-slate-200'}`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => { setIsRegister(true); setError(''); }}
            className={`flex-1 py-2 text-xs font-semibold rounded-lg transition ${isRegister ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-slate-200'}`}
          >
            Create Account
          </button>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs text-center">
            {error}
          </div>
        )}

        {successMsg && (
          <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs text-center">
            {successMsg}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {isRegister && (
            <div className="space-y-1">
              <label className="text-xs font-semibold text-slate-300">Full Name</label>
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="John Doe"
                className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-slate-200 focus:outline-none focus:border-indigo-500 transition"
              />
            </div>
          )}

          <div className="space-y-1">
            <label className="text-xs font-semibold text-slate-300">Email Address</label>
            <div className="relative">
              <Mail className="absolute left-3 top-3 h-4 w-4 text-slate-500" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="developer@company.com"
                className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-4 py-2.5 text-xs text-slate-200 focus:outline-none focus:border-indigo-500 transition"
              />
            </div>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-semibold text-slate-300">Password</label>
            <div className="relative">
              <Lock className="absolute left-3 top-3 h-4 w-4 text-slate-500" />
              <input
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="•••••••• (min 8 chars)"
                className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-4 py-2.5 text-xs text-slate-200 focus:outline-none focus:border-indigo-500 transition"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-xs py-3 rounded-xl transition shadow-lg shadow-indigo-600/20 flex items-center justify-center space-x-2"
          >
            <span>{loading ? 'Processing...' : isRegister ? 'Register Account' : 'Sign In'}</span>
            <ArrowRight className="h-4 w-4" />
          </button>
        </form>

        <div className="flex items-center space-x-3 my-2">
          <div className="h-px bg-slate-800 flex-1"></div>
          <span className="text-[11px] font-semibold text-slate-500 uppercase">Or GitHub</span>
          <div className="h-px bg-slate-800 flex-1"></div>
        </div>

        <button
          onClick={handleGitHubOAuth}
          className="w-full bg-slate-900 hover:bg-slate-800 text-slate-100 font-semibold text-xs py-3 rounded-xl border border-slate-700 transition flex items-center justify-center space-x-2 shadow-md"
        >
          <Github className="h-4 w-4" />
          <span>GitHub OAuth Sign In</span>
        </button>
      </div>
    </div>
  );
};
