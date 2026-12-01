import { useState } from 'react';
import { Check, Copy, FileText, FlaskConical, Sparkles } from 'lucide-react';
import { Button } from '../components/ui/Button';
import { AnimatePresence, motion } from 'framer-motion';
import { InteractiveCard } from '../components/fx/InteractiveCard';
import { Magnetic } from '../components/fx/Magnetic';
import { Badge, CardHeader, PageHeader } from '../components/ui/primitives';
import { useGenerateDocs, useGenerateTests } from '../services/queries';
import type { DocType, Language, TestFramework } from '../services/types';
import { cn } from '../lib/utils';

const MAX_CHARS = 20_000;

const FRAMEWORKS: { value: TestFramework; label: string; language: Language }[] = [
  { value: 'pytest', label: 'pytest', language: 'python' },
  { value: 'unittest', label: 'unittest', language: 'python' },
  { value: 'jest', label: 'Jest', language: 'typescript' },
  { value: 'vitest', label: 'Vitest', language: 'typescript' },
  { value: 'junit', label: 'JUnit 5', language: 'java' },
  { value: 'go-test', label: 'Go testing', language: 'go' },
];

const LANGUAGES: { value: Language; label: string }[] = [
  { value: 'python', label: 'Python' },
  { value: 'typescript', label: 'TypeScript' },
  { value: 'javascript', label: 'JavaScript' },
  { value: 'java', label: 'Java' },
  { value: 'go', label: 'Go' },
  { value: 'rust', label: 'Rust' },
  { value: 'csharp', label: 'C#' },
  { value: 'cpp', label: 'C++' },
];

const DOC_TYPES: { value: DocType; label: string }[] = [
  { value: 'func_doc', label: 'Docstrings' },
  { value: 'readme', label: 'README section' },
  { value: 'api_doc', label: 'API reference' },
];

export default function GeneratorsPage() {
  const [mode, setMode] = useState<'tests' | 'docs'>('tests');
  const [code, setCode] = useState('');
  const [framework, setFramework] = useState<TestFramework>('pytest');
  const [language, setLanguage] = useState<Language>('python');
  const [docType, setDocType] = useState<DocType>('func_doc');
  const [copied, setCopied] = useState(false);

  const tests = useGenerateTests();
  const docs = useGenerateDocs();
  const active = mode === 'tests' ? tests : docs;
  const output = mode === 'tests' ? tests.data?.test_code : docs.data?.documentation;

  const handleFramework = (value: TestFramework) => {
    setFramework(value);
    setLanguage(FRAMEWORKS.find((f) => f.value === value)!.language);
  };

  const generate = () => {
    if (mode === 'tests') tests.mutate({ code_snippet: code, framework, language });
    else docs.mutate({ code_snippet: code, doc_type: docType, language });
  };

  const copy = async () => {
    if (!output) return;
    await navigator.clipboard.writeText(output);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI generators"
        description="Generate unit tests or documentation for a snippet of code."
        actions={
          <div className="flex rounded-lg border border-border bg-surface p-1" role="tablist">
            {(
              [
                ['tests', 'Unit tests', FlaskConical],
                ['docs', 'Documentation', FileText],
              ] as const
            ).map(([key, label, Icon]) => (
              <button
                key={key}
                role="tab"
                aria-selected={mode === key}
                onClick={() => setMode(key)}
                className={cn(
                  'relative flex items-center gap-2 rounded-md px-3 py-1.5 text-sm font-medium transition-colors',
                  mode === key ? 'text-foreground' : 'text-muted hover:text-foreground',
                )}
              >
                {mode === key && (
                  <motion.span
                    layoutId="generator-tab-pill"
                    className="absolute inset-0 rounded-md bg-surface-raised shadow-sm ring-1 ring-inset ring-border"
                    transition={{ type: 'spring', stiffness: 460, damping: 36 }}
                  />
                )}
                <Icon className="relative h-4 w-4" /> <span className="relative">{label}</span>
              </button>
            ))}
          </div>
        }
      />

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <InteractiveCard className="flex flex-col">
          <CardHeader title="Source code" description="Paste a function, class or module" />
          <div className="flex flex-1 flex-col gap-4 p-5">
            <div className="grid grid-cols-2 gap-3">
              {mode === 'tests' ? (
                <div>
                  <label htmlFor="framework" className="label">
                    Framework
                  </label>
                  <select id="framework" className="input" value={framework} onChange={(e) => handleFramework(e.target.value as TestFramework)}>
                    {FRAMEWORKS.map((f) => (
                      <option key={f.value} value={f.value}>
                        {f.label}
                      </option>
                    ))}
                  </select>
                </div>
              ) : (
                <div>
                  <label htmlFor="doc-type" className="label">
                    Output
                  </label>
                  <select id="doc-type" className="input" value={docType} onChange={(e) => setDocType(e.target.value as DocType)}>
                    {DOC_TYPES.map((d) => (
                      <option key={d.value} value={d.value}>
                        {d.label}
                      </option>
                    ))}
                  </select>
                </div>
              )}
              <div>
                <label htmlFor="language" className="label">
                  Language
                </label>
                <select id="language" className="input" value={language} onChange={(e) => setLanguage(e.target.value as Language)}>
                  {LANGUAGES.map((l) => (
                    <option key={l.value} value={l.value}>
                      {l.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div className="flex flex-1 flex-col">
              <textarea
                value={code}
                onChange={(e) => setCode(e.target.value)}
                rows={16}
                spellCheck={false}
                maxLength={MAX_CHARS}
                aria-label="Source code"
                className="input min-h-[18rem] flex-1 resize-y font-mono text-xs leading-relaxed"
                placeholder={'def add(a: int, b: int) -> int:\n    return a + b'}
              />
              <p className="mt-1 text-right text-xs text-muted">
                {code.length.toLocaleString()} / {MAX_CHARS.toLocaleString()}
              </p>
            </div>
            <Magnetic className="flex w-full" strength={0.1} radius={50}>
              <Button size="lg" className="w-full" icon={<Sparkles className="h-4 w-4" />} loading={active.isPending} disabled={!code.trim()} onClick={generate}>
                {mode === 'tests' ? 'Generate tests' : 'Generate documentation'}
              </Button>
            </Magnetic>
          </div>
        </InteractiveCard>

        <InteractiveCard className="flex flex-col">
          <CardHeader
            title="Result"
            description={active.isPending ? 'Generating — local models can take a minute…' : 'Review generated code before committing it'}
            action={
              output && (
                <Button variant="ghost" size="sm" onClick={copy} icon={copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}>
                  {copied ? 'Copied' : 'Copy'}
                </Button>
              )
            }
          />
          <div className="flex flex-1 flex-col gap-3 p-5">
            {mode === 'tests' && !!tests.data?.edge_cases_covered.length && (
              <div className="flex flex-wrap gap-1.5">
                {tests.data.edge_cases_covered.map((e, i) => (
                  <motion.span key={e} initial={{ opacity: 0, scale: 0.8 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: i * 0.06, type: 'spring', stiffness: 400, damping: 24 }}>
                    <Badge tone="primary" className="normal-case">
                      {e}
                    </Badge>
                  </motion.span>
                ))}
              </div>
            )}
            <AnimatePresence mode="wait" initial={false}>
            <motion.pre
              key={output ? `out-${output.length}` : active.isPending ? 'pending' : 'empty'}
              initial={{ opacity: 0, y: 8, filter: 'blur(4px)' }}
              animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.35 }}
              className={cn(
                'min-h-[18rem] flex-1 overflow-auto whitespace-pre-wrap rounded-lg border border-border bg-background p-4 font-mono text-xs leading-relaxed',
                output ? 'text-slate-200' : 'text-muted',
                active.isPending && 'shimmer',
              )}
            >
              {output || (active.isPending ? 'Thinking…' : 'Output will appear here.')}
            </motion.pre>
            </AnimatePresence>
          </div>
        </InteractiveCard>
      </div>
    </div>
  );
}
