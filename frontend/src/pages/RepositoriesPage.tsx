import React, { useEffect, useState } from 'react';
import { repoService, Repository } from '../services/repoService';
import { FolderGit2, Plus, RefreshCw, CheckCircle2, Shield, Settings, ExternalLink, Inbox } from 'lucide-react';

export const RepositoriesPage: React.FC = () => {
  const [repos, setRepos] = useState<Repository[]>([]);
  const [availableRepos, setAvailableRepos] = useState<any[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [showImportModal, setShowImportModal] = useState<boolean>(false);

  const loadData = () => {
    setLoading(true);
    repoService.getUserRepos()
      .then((data) => setRepos(data))
      .catch(() => setRepos([]))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  const openImportModal = () => {
    setShowImportModal(true);
    repoService.getAvailableGitHubRepos()
      .then((data) => setAvailableRepos(data))
      .catch(() => setAvailableRepos([]));
  };

  const handleImport = (ghRepo: any) => {
    repoService.importRepo({
      github_repo_id: ghRepo.id,
      name: ghRepo.name,
      full_name: ghRepo.full_name,
      clone_url: ghRepo.clone_url,
      default_branch: ghRepo.default_branch || 'main',
      is_private: ghRepo.private,
      language: ghRepo.language,
    }).then(() => {
      setShowImportModal(false);
      loadData();
    });
  };

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-6">
      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Connected Repositories</h1>
          <p className="text-xs text-slate-400 mt-1">Manage repositories configured for automated AI pull request code reviews.</p>
        </div>

        <button
          onClick={openImportModal}
          className="flex items-center space-x-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold px-4 py-2.5 rounded-xl shadow-lg shadow-indigo-600/20 transition"
        >
          <Plus className="h-4 w-4" />
          <span>Connect Repository</span>
        </button>
      </div>

      {/* Repositories List */}
      {repos.length > 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {repos.map((repo) => (
            <div key={repo.id} className="glass-card p-6 rounded-2xl space-y-4 border border-slate-800">
              <div className="flex items-start justify-between">
                <div className="flex items-center space-x-3">
                  <div className="p-2.5 rounded-xl bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                    <FolderGit2 className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-slate-100 text-sm">{repo.full_name}</h3>
                    <span className="text-[11px] text-slate-400">{repo.language || 'Multi-language'} • Branch: {repo.default_branch}</span>
                  </div>
                </div>
                <span className="text-[10px] font-bold uppercase px-2.5 py-1 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                  {repo.status}
                </span>
              </div>

              <div className="pt-2 border-t border-slate-800/80 flex items-center justify-between text-xs">
                <div className="flex items-center space-x-4">
                  <label className="flex items-center space-x-2 cursor-pointer text-slate-300 text-xs">
                    <input type="checkbox" defaultChecked={repo.auto_review_enabled} className="rounded bg-slate-900 border-slate-700 text-indigo-600 focus:ring-0" />
                    <span>Auto-Review PRs</span>
                  </label>
                </div>

                <a
                  href={`/pull-requests?repo=${repo.id}`}
                  className="text-indigo-400 hover:text-indigo-300 font-medium flex items-center space-x-1"
                >
                  <span>View Pull Requests</span>
                  <ExternalLink className="h-3 w-3" />
                </a>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="glass-panel p-12 rounded-2xl border border-slate-800 flex flex-col items-center justify-center text-center space-y-4">
          <Inbox className="h-12 w-12 text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-semibold text-slate-200">No Repositories Connected Yet</h3>
            <p className="text-xs text-slate-400 max-w-md">Connect your GitHub repositories to activate automated AI code reviews, AST parsing, and security scanning.</p>
          </div>
          <button
            onClick={openImportModal}
            className="flex items-center space-x-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold px-4 py-2 rounded-xl transition shadow-lg shadow-indigo-600/20"
          >
            <Plus className="h-4 w-4" />
            <span>Connect GitHub Repository</span>
          </button>
        </div>
      )}

      {/* Import Modal */}
      {showImportModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="glass-panel max-w-xl w-full p-6 rounded-2xl space-y-4 border border-slate-800">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-base font-semibold text-slate-100">Connect GitHub Repositories</h3>
              <button onClick={() => setShowImportModal(false)} className="text-slate-400 hover:text-slate-200">✕</button>
            </div>

            <div className="space-y-3 max-h-80 overflow-y-auto pr-1">
              {availableRepos.length > 0 ? (
                availableRepos.map((ghRepo) => (
                  <div key={ghRepo.id} className="flex items-center justify-between p-3 rounded-xl bg-slate-900 border border-slate-800 hover:border-indigo-500/40 transition">
                    <div>
                      <div className="font-semibold text-xs text-slate-200">{ghRepo.full_name}</div>
                      <div className="text-[11px] text-slate-400">{ghRepo.language || 'Code Repository'}</div>
                    </div>
                    <button
                      onClick={() => handleImport(ghRepo)}
                      className="bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-medium px-3 py-1.5 rounded-lg transition"
                    >
                      Import
                    </button>
                  </div>
                ))
              ) : (
                <div className="p-6 text-center text-xs text-slate-400">
                  Please sign in with GitHub or configure your GitHub Access Token in Settings to load repositories.
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
