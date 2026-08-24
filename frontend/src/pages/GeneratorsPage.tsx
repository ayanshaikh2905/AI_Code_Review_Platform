import React, { useState } from 'react';
import { Sparkles, Code2, Copy, Check, FileText } from 'lucide-react';
import { api } from '../services/api';

export const GeneratorsPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'test' | 'doc'>('test');
  const [codeSnippet, setCodeSnippet] = useState<string>('');
  const [framework, setFramework] = useState<string>('pytest');
  const [docType, setDocType] = useState<string>('func_doc');
  const [output, setOutput] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);
  const [copied, setCopied] = useState<boolean>(false);

  const handleGenerate = () => {
    if (!codeSnippet.trim()) {
      alert('Please paste code into the input area first.');
      return;
    }
    setLoading(true);
    if (activeTab === 'test') {
      api.post('/generator/test', {
        code_snippet: codeSnippet,
        framework,
        language: 'python',
      })
        .then((res) => setOutput(res.data.test_code))
        .catch((err) => setOutput(`// Error generating tests: ${err.message || 'API call failed'}`))
        .finally(() => setLoading(false));
    } else {
      api.post('/generator/doc', {
        code_snippet: codeSnippet,
        doc_type: docType,
        language: 'python',
      })
        .then((res) => setOutput(res.data.documentation))
        .catch((err) => setOutput(`// Error generating documentation: ${err.message || 'API call failed'}`))
        .finally(() => setLoading(false));
    }
  };

  const copyToClipboard = () => {
    navigator.clipboard.writeText(output);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">AI Code Generators</h1>
          <p className="text-xs text-slate-400 mt-1">Generate Pytest/Jest/JUnit test suites and docstrings automatically using LLMs.</p>
        </div>

        {/* Tab Switcher */}
        <div className="flex items-center space-x-2 bg-slate-900 p-1 rounded-xl border border-slate-800">
          <button
            onClick={() => setActiveTab('test')}
            className={`px-4 py-2 rounded-lg text-xs font-semibold transition ${
              activeTab === 'test' ? 'bg-indigo-600 text-white shadow-md' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Unit Test Generator
          </button>
          <button
            onClick={() => setActiveTab('doc')}
            className={`px-4 py-2 rounded-lg text-xs font-semibold transition ${
              activeTab === 'doc' ? 'bg-indigo-600 text-white shadow-md' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Doc Generator
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Code Input Card */}
        <div className="glass-panel p-6 rounded-2xl space-y-4 border border-slate-800">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider">Source Code Input</h3>
            {activeTab === 'test' ? (
              <select
                value={framework}
                onChange={(e) => setFramework(e.target.value)}
                className="bg-slate-950 border border-slate-800 text-slate-300 text-xs rounded-lg px-2.5 py-1"
              >
                <option value="pytest">Pytest (Python)</option>
                <option value="jest">Jest (TypeScript/JS)</option>
                <option value="junit">JUnit (Java)</option>
              </select>
            ) : (
              <select
                value={docType}
                onChange={(e) => setDocType(e.target.value)}
                className="bg-slate-950 border border-slate-800 text-slate-300 text-xs rounded-lg px-2.5 py-1"
              >
                <option value="func_doc">Docstrings</option>
                <option value="readme">README Section</option>
                <option value="api_doc">API Specs</option>
              </select>
            )}
          </div>

          <textarea
            value={codeSnippet}
            onChange={(e) => setCodeSnippet(e.target.value)}
            rows={12}
            className="w-full bg-slate-950 border border-slate-800 rounded-xl p-4 font-mono text-xs text-slate-200 focus:outline-none focus:border-indigo-500 transition"
            placeholder="Paste your source code snippet here..."
          />

          <button
            onClick={handleGenerate}
            disabled={loading}
            className="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-xs py-3 rounded-xl transition shadow-lg shadow-indigo-600/20 flex items-center justify-center space-x-2"
          >
            <Sparkles className="h-4 w-4" />
            <span>{loading ? 'Generating Output...' : activeTab === 'test' ? 'Generate Unit Tests' : 'Generate Technical Documentation'}</span>
          </button>
        </div>

        {/* AI Output Card */}
        <div className="glass-panel p-6 rounded-2xl space-y-4 border border-slate-800 flex flex-col justify-between">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider">AI Generated Output</h3>
              {output && (
                <button
                  onClick={copyToClipboard}
                  className="flex items-center space-x-1 text-xs font-medium text-slate-400 hover:text-indigo-400 transition"
                >
                  {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
                  <span>{copied ? 'Copied!' : 'Copy Code'}</span>
                </button>
              )}
            </div>

            <pre className="bg-slate-950 border border-slate-800 rounded-xl p-4 font-mono text-xs text-emerald-400 overflow-x-auto min-h-[300px] whitespace-pre-wrap">
              {output || '// Generated AI output will appear here after clicking Generate...'}
            </pre>
          </div>
        </div>
      </div>
    </div>
  );
};
