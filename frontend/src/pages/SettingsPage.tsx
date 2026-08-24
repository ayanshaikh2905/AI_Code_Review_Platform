import React, { useState } from 'react';
import { Cpu, Key, Sliders, Shield, Save } from 'lucide-react';

export const SettingsPage: React.FC = () => {
  const [llmProvider, setLlmProvider] = useState<'ollama' | 'openai'>('ollama');
  const [ollamaUrl, setOllamaUrl] = useState('http://localhost:11434');
  const [ollamaModel, setOllamaModel] = useState('codellama:7b');
  const [openaiKey, setOpenaiKey] = useState('');
  const [saved, setSaved] = useState(false);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  };

  return (
    <div className="p-8 max-w-4xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">Platform Settings</h1>
        <p className="text-xs text-slate-400 mt-1">Configure LLM Provider engines, vector stores, and platform security credentials.</p>
      </div>

      <form onSubmit={handleSave} className="space-y-6">
        {/* LLM Engine Configuration */}
        <div className="glass-panel p-6 rounded-2xl space-y-4 border border-slate-800">
          <div className="flex items-center space-x-2 text-sm font-semibold text-slate-200">
            <Cpu className="h-4 w-4 text-indigo-400" />
            <span>AI LLM Provider Settings</span>
          </div>

          <div className="grid grid-cols-2 gap-4 pt-2">
            <label
              onClick={() => setLlmProvider('ollama')}
              className={`p-4 rounded-xl border cursor-pointer flex items-center space-x-3 transition ${
                llmProvider === 'ollama' ? 'bg-indigo-600/10 border-indigo-500 text-slate-100' : 'bg-slate-950 border-slate-800 text-slate-400'
              }`}
            >
              <input type="radio" name="provider" checked={llmProvider === 'ollama'} onChange={() => {}} className="text-indigo-600" />
              <div>
                <div className="text-xs font-bold">Ollama (Local Offline LLM)</div>
                <div className="text-[11px] text-slate-400">Free, self-hosted local model runner</div>
              </div>
            </label>

            <label
              onClick={() => setLlmProvider('openai')}
              className={`p-4 rounded-xl border cursor-pointer flex items-center space-x-3 transition ${
                llmProvider === 'openai' ? 'bg-indigo-600/10 border-indigo-500 text-slate-100' : 'bg-slate-950 border-slate-800 text-slate-400'
              }`}
            >
              <input type="radio" name="provider" checked={llmProvider === 'openai'} onChange={() => {}} className="text-indigo-600" />
              <div>
                <div className="text-xs font-bold">OpenAI GPT-4</div>
                <div className="text-[11px] text-slate-400">Cloud API endpoint fallback</div>
              </div>
            </label>
          </div>

          {llmProvider === 'ollama' ? (
            <div className="space-y-3 pt-2">
              <div>
                <label className="text-xs font-semibold text-slate-300">Ollama Server Base URL</label>
                <input
                  type="text"
                  value={ollamaUrl}
                  onChange={(e) => setOllamaUrl(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl p-2.5 text-xs font-mono text-slate-200 mt-1"
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-300">Ollama Code Model</label>
                <input
                  type="text"
                  value={ollamaModel}
                  onChange={(e) => setOllamaModel(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl p-2.5 text-xs font-mono text-slate-200 mt-1"
                />
              </div>
            </div>
          ) : (
            <div className="space-y-3 pt-2">
              <div>
                <label className="text-xs font-semibold text-slate-300">OpenAI API Key</label>
                <input
                  type="password"
                  value={openaiKey}
                  onChange={(e) => setOpenaiKey(e.target.value)}
                  placeholder="sk-proj-..."
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl p-2.5 text-xs font-mono text-slate-200 mt-1"
                />
              </div>
            </div>
          )}
        </div>

        <button
          type="submit"
          className="bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-xs px-6 py-3 rounded-xl transition shadow-lg shadow-indigo-600/20 flex items-center space-x-2"
        >
          <Save className="h-4 w-4" />
          <span>{saved ? 'Settings Saved!' : 'Save Configurations'}</span>
        </button>
      </form>
    </div>
  );
};
