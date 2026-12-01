import { useEffect, useState, type FormEvent } from 'react';
import { Cpu, Github, User, Webhook } from 'lucide-react';
import { Button } from '../components/ui/Button';
import { InteractiveCard } from '../components/fx/InteractiveCard';
import { Stagger, StaggerItem } from '../components/fx/motion';
import { Badge, CardHeader, PageHeader, Skeleton } from '../components/ui/primitives';
import { useDisconnectGitHub, useMe, useSystemInfo, useUpdateProfile } from '../services/queries';
import { useAuthStore } from '../store/useAuthStore';
import { toast } from '../store/useToastStore';
import { getErrorMessage } from '../lib/utils';
import { startGitHubOAuth } from '../lib/oauth';

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between">
      <span className="text-sm text-muted">{label}</span>
      <span className="text-sm text-foreground">{children}</span>
    </div>
  );
}

export default function SettingsPage() {
  const me = useMe();
  const system = useSystemInfo();
  const updateProfile = useUpdateProfile();
  const disconnect = useDisconnectGitHub();
  const setUser = useAuthStore((s) => s.setUser);
  const [fullName, setFullName] = useState('');
  const [connecting, setConnecting] = useState(false);

  useEffect(() => {
    if (me.data) {
      setFullName(me.data.full_name ?? '');
      setUser(me.data); // keep the cached profile in the header fresh
    }
  }, [me.data, setUser]);

  const saveProfile = (e: FormEvent) => {
    e.preventDefault();
    updateProfile.mutate({ full_name: fullName.trim() }, { onSuccess: () => toast.success('Profile updated') });
  };

  const connectGitHub = async () => {
    setConnecting(true);
    try {
      await startGitHubOAuth('/settings');
    } catch (err) {
      toast.error('GitHub unavailable', getErrorMessage(err));
      setConnecting(false);
    }
  };

  return (
    <Stagger className="max-w-3xl space-y-6">
      <PageHeader title="Settings" description="Your profile, GitHub connection and the server's AI configuration." />

      <StaggerItem>
      <InteractiveCard>
        <CardHeader title={<span className="flex items-center gap-2"><User className="h-4 w-4 text-muted" /> Profile</span>} />
        {me.isLoading ? (
          <div className="p-5"><Skeleton className="h-20" /></div>
        ) : (
          <form onSubmit={saveProfile} className="space-y-4 p-5">
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="name" className="label">Full name</label>
                <input id="name" className="input" value={fullName} onChange={(e) => setFullName(e.target.value)} maxLength={255} />
              </div>
              <div>
                <label htmlFor="email" className="label">Email</label>
                <input id="email" className="input" value={me.data?.email ?? ''} disabled />
              </div>
            </div>
            <div className="flex justify-end">
              <Button type="submit" loading={updateProfile.isPending} disabled={fullName.trim() === (me.data?.full_name ?? '')}>
                Save changes
              </Button>
            </div>
          </form>
        )}
      </InteractiveCard>
      </StaggerItem>

      <StaggerItem>
      <InteractiveCard>
        <CardHeader
          title={<span className="flex items-center gap-2"><Github className="h-4 w-4 text-muted" /> GitHub</span>}
          description="Required to list repositories, read diffs and post review comments."
        />
        <div className="flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between">
          {me.data?.github_connected ? (
            <>
              <div className="flex items-center gap-2 text-sm">
                <Badge tone="success">Connected</Badge>
                {me.data.github_username && <span className="text-foreground">@{me.data.github_username}</span>}
              </div>
              <Button
                variant="secondary"
                loading={disconnect.isPending}
                onClick={() => disconnect.mutate(undefined, { onSuccess: () => toast.success('GitHub disconnected') })}
              >
                Disconnect
              </Button>
            </>
          ) : (
            <>
              <div className="flex items-center gap-2 text-sm">
                <Badge tone="neutral">Not connected</Badge>
              </div>
              <Button icon={<Github className="h-4 w-4" />} loading={connecting} onClick={connectGitHub} disabled={system.data && !system.data.github_oauth_enabled}>
                Connect GitHub
              </Button>
            </>
          )}
        </div>
        {system.data && !system.data.github_oauth_enabled && (
          <p className="border-t border-border px-5 py-3 text-xs text-muted">
            GitHub OAuth isn't configured on this server. Set <code className="font-mono">GITHUB_CLIENT_ID</code> and{' '}
            <code className="font-mono">GITHUB_CLIENT_SECRET</code> in the backend environment.
          </p>
        )}
      </InteractiveCard>
      </StaggerItem>

      <StaggerItem>
      <InteractiveCard>
        <CardHeader
          title={<span className="flex items-center gap-2"><Cpu className="h-4 w-4 text-muted" /> AI engine & integrations</span>}
          description="Configured by the server administrator through environment variables."
        />
        <div className="divide-y divide-border px-5">
          {system.isLoading ? (
            <Skeleton className="my-4 h-24" />
          ) : system.data ? (
            <>
              <Row label="LLM provider"><span className="capitalize">{system.data.llm_provider}</span></Row>
              <Row label="Model"><span className="font-mono text-xs">{system.data.llm_model}</span></Row>
              <Row label="GitHub webhooks">
                <span className="flex items-center gap-1.5">
                  <Webhook className="h-3.5 w-3.5 text-muted" />
                  {system.data.webhooks_enabled ? <Badge tone="success">Enabled</Badge> : <Badge tone="neutral">Not configured</Badge>}
                </span>
              </Row>
              <Row label="Server version"><span className="font-mono text-xs">{system.data.version} · {system.data.environment}</span></Row>
            </>
          ) : null}
        </div>
      </InteractiveCard>
      </StaggerItem>
    </Stagger>
  );
}
